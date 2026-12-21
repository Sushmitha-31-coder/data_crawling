import scrapy
from ..items import ProductItem, CategoryDetailsItem
import pyodbc
import json
import datetime
import os
import re

from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class A220lvProductsSpider(scrapy.Spider):
    name = "220lv_products"

    headers = {
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36",
        "sec-ch-ua": '"Google Chrome";v="155", "Chromium";v="155", "Not(A:Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    custom_settings = {
        "DOWNLOAD_DELAY": 0.1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

    # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.site_id = 1197
        site = get_site_config(self.site_id)
        print(site)

        self.site_code = site["site_code"]
        self.category_table = site["category_table"]
        print(self.category_table)
        self.products_table = site["product_table"]
        self.archive_table = site["archive_table"]

        print("SITE CODE:", self.site_code, flush=True)
        now = datetime.datetime.now()
        log_date = now.strftime("%Y-%m-%d")

        if self.site_code:
            log_dir = rf"C:\Logs\{self.site_code}"
        else:
            log_dir = r"C:\Logs\{site_code}"

        os.makedirs(log_dir, exist_ok=True)
        self.log_file_path = os.path.join(
            log_dir, f"product_update_errors_{log_date}.log"
        )
        print("LOG FILE:", self.log_file_path, flush=True)

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------

    def write_log(self, message):
        error_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.log_file_path, "a", encoding="utf-8") as log_file:
            log_file.write(f"[{error_time}] {message}\n")

    @staticmethod
    def base_meta(meta):
        """Category-level values that must travel with every request."""
        return {
            "cat_id": meta["cat_id"],
            "category_name": meta["category_name"],
            "category_url": meta["category_url"],
            "currentversion": meta["currentversion"],
            "site_id": meta["site_id"],
            "site_code": meta["site_code"],
            "usdequal": meta["usdequal"],
            "category_table": meta["category_table"],
        }

    # ------------------------------------------------------------------
    # START
    # ------------------------------------------------------------------

    async def start(self):
        print("######## START REQUESTS ########", flush=True)

        connection = get_connection()
        cursor = connection.cursor()

        site_id = self.site_id
        site_code = self.site_code
        category_table = self.category_table
        products_table = self.products_table
        archive_table = self.archive_table
        print(category_table)
        print(products_table)
        print(archive_table)

        max_vsel = f"SELECT TOP 1 RecordDate, Version FROM {archive_table} WITH (NOLOCK) ORDER BY RecordDate DESC"

        try:
            cursor.execute(max_vsel)
            max_vrow = cursor.fetchone()
            currentversion = (max_vrow.Version + 1) if max_vrow else 1
            print(f"Current Version: {currentversion}")

        except (pyodbc.ProgrammingError, Exception) as e:
            if "Invalid object name" in str(e):
                currentversion = 1
            else:
                print(f"An unexpected database error occurred: {e}")
                raise e

        usdequal = get_conversion_rate(site_code)
        sql = f"SELECT SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion FROM {category_table} WITH (NOLOCK) WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL AND SubCategoryName NOT LIKE '%all%' ORDER BY SubCategoryID"

        cursor.execute(sql)
        rows = cursor.fetchall()
        print("TOTAL CATEGORY URLS:", len(rows))

        self.site_code = site_code
        self.currentversion = currentversion

        for row in rows:

            cat_id = row[0]
            category_name = row[1]
            category_url = row[2]
            category_version = row[3]

            print("REQUESTING CATEGORY:", category_name)
            print("URL:", category_url)
            if not category_url:
                print(f"SKIPPING CATEGORY: {category_name} - URL is empty", flush=True)
                continue
            if category_version is not None and category_version >= currentversion:
                print(
                    f"ALREADY CATEGORY DOWNLOADED: "
                    f"{category_name} | "
                    f"DB VERSION: {category_version} | "
                    f"CURRENT VERSION: {currentversion}"
                )
                continue

            yield scrapy.Request(
                url=category_url,
                headers=self.headers,
                callback=self.parse,
                meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    # "handle_httpstatus_all": True,
                    "product_count": 0,
                },
                dont_filter=True,
            )

        cursor.close()
        connection.close()

    # ------------------------------------------------------------------
    # CATEGORY / LISTING PAGE
    # ------------------------------------------------------------------

    def parse(self, response):

        print("\n======================================")
        print("Parse CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
        print("======================================")

        meta = response.meta
        cat_id = meta["cat_id"]
        category_url = meta["category_url"]
        category_table = meta["category_table"]
        currentversion = meta["currentversion"]
        site_code = meta["site_code"]

        # running total of products seen in this category (all pages)
        product_count = meta.get("product_count", 0)

        products_table = self.products_table
        resp_data = response.xpath(
            './/div[starts-with(@class, "c-product-card   product-block")]/@widget-data'
        ).getall()

        product_count += len(resp_data)

        new_products = []  # products needing a detail-page request

        connection = get_connection()
        cursor = connection.cursor()

        try:
            for div_data in resp_data:
                prd_data = json.loads(div_data)

                product_id = prd_data["productId"]
                img_url = prd_data["photoUrl"]
                title = prd_data["title"]
                product_url = response.urljoin(prd_data["url"])
                try:
                    brand = prd_data["dataLayerItem"]["item_brand"]
                except:
                    brand=""
                price = prd_data["dataLayerItem"]["price"]
                mrp_price = prd_data["dataLayerItem"].get("regular_price", "")
                stock = prd_data["dataLayerItem"]["quantity"]
                is_available = 1 if stock != 0 else 2

                listing = {
                    "title": title,
                    "product_id": product_id,
                    "img_url": img_url,
                    "product_url": product_url,
                    "brand": brand,
                    "price": price,
                    "mrp_price": mrp_price,
                    "is_available": is_available,
                }

                print("PRODUCT URL:", product_url)

                cursor.execute(
                    f"""SELECT productid, description, Version FROM {products_table} WHERE ProductURL = ?""",
                    (product_url,),
                )
                product_record = cursor.fetchone()

                # ---- already scraped in this version -> skip ----
                if product_record and product_record[2] == currentversion:
                    self.write_log(
                        f"PRODUCT RECORD IS SAME VERSION - ProductId : {product_record[0]} - ProductVersion : {product_record[2]}"
                    )
                    continue

                # ---- existing product with description -> use listing data only ----
                if (
                    product_record
                    and product_record[0]
                    and product_record[1]
                    and product_record[1].strip()
                ):
                    print("Calling existing product function")
                    self.write_log(
                        f"Calling existing product function - ProductID : {product_record[0]} - ProductVersion : {product_record[2]}"
                    )
                    yield from self.existing_product(
                        response=response,
                        listing=listing,
                        productid=product_record[0],
                    )
                else:
                    # ---- new product (or empty description) -> detail page ----
                    new_products.append(listing)
        finally:
            cursor.close()
            connection.close()

        print("NEW PRODUCTS TO OPEN:", len(new_products), flush=True)

        # --------------------------------------------------
        # REQUEST DETAIL PAGES FOR NEW PRODUCTS
        # --------------------------------------------------
        for listing in new_products:
            product_meta = self.base_meta(meta)
            product_meta.update(listing)
            product_meta["product_count"] = product_count
            # product_meta["handle_httpstatus_all"] = True

            yield scrapy.Request(
                url=listing["product_url"],
                headers=self.headers,
                callback=self.product_parse,
                meta=product_meta,
                dont_filter=True,
            )

        # --------------------------------------------------
        # NEXT PAGE / CATEGORY FINISHED
        # --------------------------------------------------
        next_page = response.xpath('.//link[@rel="next"]/@href').get()
        print("NEXT PAGE:", next_page)

        if next_page:
            next_page_url = next_page.replace(
                "https://220.lv/lvhttps://220.lv/lv/", "https://220.lv/lv/"
            )
            next_meta = self.base_meta(meta)
            # next_meta["handle_httpstatus_all"] = True
            next_meta["product_count"] = product_count

            yield response.follow(
                url=next_page_url,
                headers=self.headers,
                callback=self.parse,
                meta=next_meta,
                dont_filter=True,
            )
        else:
            print("NO MORE PAGES", flush=True)
            print("FINAL PRODUCT COUNT:", product_count, flush=True)

            item = CategoryDetailsItem()
            item["cat_id"] = cat_id
            item["category_url"] = category_url
            item["category_table"] = category_table
            item["currentversion"] = currentversion
            item["product_count"] = product_count
            item["site_code"] = site_code

            print("######## CATEGORY UPDATE ITEM ########", flush=True)
            yield item

    # ------------------------------------------------------------------
    # PRODUCT DETAIL PAGE (new products)
    # ------------------------------------------------------------------

    def product_parse(self, response):

        print("\n======================================")
        print("PRODUCT PAGE:", response.url)
        print("STATUS:", response.status)
        print("======================================")

        meta = response.meta

        title = meta["title"]
        product_id = meta["product_id"]
        img_url = meta["img_url"]
        product_url = meta["product_url"]
        brand = meta["brand"]
        price = meta["price"]
        mrp_price = meta["mrp_price"]
        is_available = meta["is_available"]

        rating = (
            response.xpath(
                './/div[@class="c-product__reviews"]//span[@class="c-rating__average"]/text()'
            ).get()
            or ""
        ).strip()

        no_of_rating = (
            response.xpath(
                './/div[@class="c-product__reviews"]//a[@class="c-link c-rating__count"]/span/text()'
            ).get()
            or ""
        ).replace(")", "").replace("(", "").strip()

        parts = response.xpath(
            './/div[@id="description-collapsible"]//text()[not(ancestor::a) and not(ancestor::script) and not(ancestor::style)]'
        ).getall()
        description = " ".join(t.strip() for t in parts if t.strip())

        img_list = response.xpath(
            './/div[@class="c-gallery-slides__inner"]//div[starts-with(@class, "c-gallery-slide")]//img/@src'
        ).getall()
        image = "|".join(dict.fromkeys(img_list))

        print("RATING:", rating, "| TOTAL RATINGS:", no_of_rating)
        print("DESCRIPTION:", description[:100])
        print("IMAGES:", image)
        print("-" * 80)

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["was_price"] = mrp_price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item["ProductCodeName"] = "SKU"
        item["ProductCodevalue"] = product_id
        item["is_available"] = is_available
        item["brand"] = brand
        item["rating"] = rating
        item["product_rating"] = rating
        item["product_total_ratings"] = no_of_rating
        item["description"] = description
        item["ingredients"] = ""
        item["multiimage_url"] = image
        item["qty"] = ""
        item["cat_id"] = meta["cat_id"]
        item["category_name"] = meta["category_name"]
        item["category_url"] = meta["category_url"]
        item["currentversion"] = meta["currentversion"]
        item["site_id"] = meta["site_id"]
        item["site_code"] = meta["site_code"]
        item["usdequal"] = meta["usdequal"]
        item["category_table"] = meta["category_table"]

        yield item

    # ------------------------------------------------------------------
    # EXISTING PRODUCT (data comes from the listing page only)
    # ------------------------------------------------------------------

    def existing_product(self, response, listing, productid):

        print("\n======================================")
        print("EXISTING PRODUCT:", listing["product_url"])
        print("Product ID (DB):", productid)
        print("======================================")

        meta = response.meta

        item = ProductItem()

        item["title"] = listing["title"]
        item["price"] = listing["price"]
        item["was_price"] = listing["mrp_price"]
        item["link"] = listing["product_url"]
        item["img"] = listing["img_url"]
        item["sku"] = listing["product_id"]
        item["ProductCodeName"] = "SKU"
        item["ProductCodevalue"] = listing["product_id"]
        item["brand"] = listing["brand"]
        item["is_available"] = listing["is_available"]
        item["cat_id"] = meta["cat_id"]
        item["category_name"] = meta["category_name"]
        item["category_url"] = meta["category_url"]
        item["currentversion"] = meta["currentversion"]
        item["site_id"] = meta["site_id"]
        item["site_code"] = meta["site_code"]
        item["usdequal"] = meta["usdequal"]
        item["category_table"] = meta["category_table"]

        yield item