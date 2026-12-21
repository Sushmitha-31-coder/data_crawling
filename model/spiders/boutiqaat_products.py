import re
import json
import scrapy
import pyodbc
from urllib.parse import urlparse

from ..items import ProductItem
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class BoutiqaatProductsSpider(scrapy.Spider):
    name = "boutiqaat_products"
    # allowed_domains left out on purpose: the API is on a different domain

    api_url = "https://ksa-api.boutiqaat.com/searchplus/rest/V2/productList/search"
    page_size = 20

    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en",
        "content-type": "application/json",
        "origin": "https://www.boutiqaat.com",
        "referer": "https://www.boutiqaat.com/",
        "priority": "u=1, i",
        "sec-ch-ua": '"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
        "param": json.dumps({
            "gender": "4194",
            "app_version": "8.0.0",
            "platform": "web",
            "deviceId": "1792994560875-72288",
            "customer_id": "uid-1792994560890-10723",
            "exp_list": {
                "exp-97061": "true", "exp-57226": "New", "exp-18355": "boutiqaat b",
                "exp-55139": "disabled", "exp-96160": "default", "exp-36818": "disabled",
                "exp-95501": "unbxd", "exp-78225": "a", "exp-18701": "disabled",
                "exp-82838": "teste", "exp-25877": "Exp A",
            },
        }),
    }



    # ------------------------------------------------------------------
    # START: read categories from DB
    # ------------------------------------------------------------------
    async def start(self):
        print("######## START REQUESTS ########")

        connection = get_connection()
        cursor = connection.cursor()

        site_id = 1076   # <-- CHANGE to the Boutiqaat site id
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        archive_table = site["archive_table"]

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

        sql = f"""SELECT SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion
                  FROM {category_table} WITH (NOLOCK)
                  WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL)
                  AND PriceICCategoryID IS NOT NULL
                  ORDER BY SubCategoryID"""
        cursor.execute(sql)
        rows = cursor.fetchall()
        print("TOTAL CATEGORY URLS:", len(rows))

        cursor.close()
        connection.close()

        for row in rows:
            cat_id = row[0]
            category_name = row[1]
            category_url = row[2]
            category_version = row[3]

            print("REQUESTING CATEGORY:", category_name, "|", category_url)

            if not category_url:
                print(f"SKIPPING CATEGORY: {category_name} - URL is empty", flush=True)
                continue

            if category_version is not None and category_version >= currentversion:
                print(f"ALREADY CATEGORY DOWNLOADED: {category_name} | "
                      f"DB VERSION: {category_version} | CURRENT VERSION: {currentversion}")
                continue

            meta = {
                "cat_id": cat_id,
                "category_name": category_name,
                "category_url": category_url,
                "currentversion": currentversion,
                "site_id": site_id,
                "site_code": site_code,
                "usdequal": usdequal,
                "category_table": category_table,
                "page": 1,
                "product_count": 0,
            }
            yield self.get_page(meta)

    # ------------------------------------------------------------------
    # Build the API request for one page of a category
    # ------------------------------------------------------------------
    def get_page(self, meta):
        path = urlparse(meta["category_url"]).path.strip("/")
        parts = path.split("/")
        lang = parts[0].replace("-", "_")
        slug = "/".join(parts[2:]) + "/"

        body = {
            "countryCodeAndLanguage": lang,
            "searchString": "",
            "facets": None,
            "numberOfRecords": self.page_size,
            "pageNumber": meta["page"],
            "sortKey": "",
            "sortDirection": "",
            "productIds": "",
            "plpType": "Category",
            "skuCode": "",
            "label": "",
            "isExclusive": False,
            "isHomePick": False,
            "isNew": False,
            "trending": False,
            "isOutlet": False,
            "categoryId": "",
            "filterCategoryIds": "",
            "brandIds": "",
            "celebrityId": "",
            "slug": slug,
        }
        return scrapy.Request(
            self.api_url,
            method="POST",
            headers=self.headers,
            body=json.dumps(body),
            callback=self.parse,
            meta=dict(meta),
            dont_filter=True,
        )

    # ------------------------------------------------------------------
    # Category page (API) -> product urls + next page
    # ------------------------------------------------------------------
    def parse(self, response):
        meta = response.meta
        page = meta["page"]
        print("CATEGORY:", meta["category_name"], "| PAGE:", page, "| STATUS:", response.status)

        try:
            json_data = response.json()
            data = json_data.get("products") or []
            products = data[0] if data and isinstance(data[0], list) else data
        except Exception as e:
            self.logger.error(f"Bad JSON {meta['category_url']} page {page}: {e}")
            products = []

        for p in products:
            product_url = p.get("product_url")
            if not product_url:
                continue
            yield scrapy.Request(
                url=product_url,
                callback=self.product_parse,
                meta=dict(meta),
                dont_filter=True,
            )

        meta["product_count"] += len(products)

        # more pages?
        if len(products) >= self.page_size:
            next_meta = dict(meta)
            next_meta["page"] = page + 1
            yield self.get_page(next_meta)
        else:
            print("No more pages to scrape")
            self.finish_category(meta)

    # ------------------------------------------------------------------
    # Last page reached -> update category version + product count
    # ------------------------------------------------------------------
    def finish_category(self, meta):
        product_count = meta["product_count"]
        print("FINAL PRODUCT COUNT:", product_count, flush=True)

        connection = get_connection()
        cursor = connection.cursor()

        sql = f"""
            UPDATE {meta["category_table"]}
            SET CurrentVersion = ?, ActualProductCount = ?
            WHERE SubCategoryURL = ?
        """
        values = (meta["currentversion"], product_count, meta["category_url"])
        cursor.execute(sql, values)
        connection.commit()

        cursor.close()
        connection.close()

    # ------------------------------------------------------------------
    # Product page -> item (the pipeline inserts it into the product table)
    # ------------------------------------------------------------------
    def product_parse(self, response):
        meta = response.meta
        try:
            script_data = response.xpath('.//script[@id="__NEXT_DATA__"]/text()').get()
            if not script_data:
                self.logger.warning(f"SKIPPED (no __NEXT_DATA__): {response.url}")
                return

            json_data = json.loads(script_data)
            props = json_data["props"]["pageProps"]["response"]

            for data in props:
                image_list = []
                for g in (data.get("gallery_images") or []):
                    if g.get("image"):
                        image_list.append(g["image"])

                item = ProductItem()
                item["title"] = data.get("name")
                item["price"] = data.get("final_price_with_tax")
                item["link"] = response.url
                item["img"] = data.get("image_url")
                item["sku"] = data.get("sku")
                item["brand"] = data.get("brand_name")
                item["rating"] = data.get("star")
                item["product_rating"] = data.get("star")
                item["product_total_ratings"] = data.get("rating")
                item["description"] = data.get("description") or ""
                item["ingredients"] = ""
                item["multiimage_url"] = "|".join(image_list)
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

        except Exception as e:
            # skip this product and carry on with the next request
            self.logger.error(f"SKIPPED {response.url} -> {type(e).__name__}: {e}")
            return