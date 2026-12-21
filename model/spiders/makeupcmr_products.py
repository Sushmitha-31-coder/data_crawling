
import scrapy
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
import json
import scrapy
import json
import re
import chompjs
from ..items import ProductItem
import sys
import pyodbc
import re
import html
from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate
import chompjs

def clean(text):
    """Collapse whitespace, including the narrow no-break space (U+202F)."""
    if not text:
        return None
    return re.sub(r"[\s\u202f\u00a0]+", " ", text).strip() or None


class MakeupcmrProductsSpider(scrapy.Spider):
    name = "makeupcmr_products"
    allowed_domains = ["www.essmakeupstore.com"]
    start_urls = ["https://www.essmakeupstore.com"]

    start_urls = ["https://www.essmakeupstore.com/shop/foundation"]


    # ------------------------------------------------

    custom_settings = {
        "DOWNLOAD_HANDLERS": {
            "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
            "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
        },
        "TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",
        "PLAYWRIGHT_BROWSER_TYPE": "chromium",
        "PLAYWRIGHT_LAUNCH_OPTIONS": {"headless": True},
        "ROBOTSTXT_OBEY": True,
        "DOWNLOAD_DELAY": 5,
        "AUTOTHROTTLE_ENABLED": True,
        "USER_AGENT": "Mozilla/5.0 (compatible; personal-research-bot)",
        "FEED_EXPORT_ENCODING": "utf-8",
    }

    domain="https://www.essmakeupstore.com"
    # async def start(self):
    #     for url in self.start_urls:
    #         yield scrapy.Request(
    #             url,
    #             meta={
    #                 "playwright": True,
    #                 # Wait until network is idle so the JS has loaded products
    #                 "playwright_page_goto_kwargs": {"wait_until": "networkidle"},
    #             },
    #             callback=self.parse,
    #         )

    async def start(self):
        
        print("######## START REQUESTS ########")

        connection = get_connection()
        cursor = connection.cursor()
        """site_config.load_site_config()

        print(site_config.SITE_ID)
        print(site_config.SITE_CODE)
        print(site_config.CATEGORY_TABLE)
        print(site_config.PRODUCT_TABLE)
        print(site_config.ARCHIVE_TABLE)
        site_id = site_config.SITE_ID
        site_code = site_config.SITE_CODE
        category_table = site_config.CATEGORY_TABLE
        archive_table = site_config.ARCHIVE_TABLE"""
        site_id = 1252
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        product_table = site["product_table"]
        archive_table = site["archive_table"]
        # archive_table = f"{site_code}_Products_Archive"
        print(category_table)
        print(archive_table)
        # exit()
        max_vsel = f"SELECT TOP 1 RecordDate, Version FROM {archive_table} WITH (NOLOCK) ORDER BY RecordDate DESC"

        try:
            cursor.execute(max_vsel)
            max_vrow = cursor.fetchone()
            currentversion = (max_vrow.Version + 1) if max_vrow else 1
            print(f"Current Version: {currentversion}")

        except (pyodbc.ProgrammingError, Exception) as e:
            # Check if the error is due to a missing table
            if "Invalid object name" in str(e):
                # print("Table does not exist. Defaulting version to 1.")
                currentversion = 1
            else:
                print(f"An unexpected database error occurred: {e}")
                raise e

        # category_table = f"{site_code}_Categories"

        usdequal = get_conversion_rate(site_code)
        # print(usdequal)
        # exit()
        sql = f"SELECT SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion FROM {category_table} WITH (NOLOCK) WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"

        cursor.execute(sql)
        rows = cursor.fetchall()
        print("TOTAL CATEGORY URLS:", len(rows))
        # exit()

        for row in rows:

            cat_id = row[0]
            category_name = row[1]
            category_url = row[2]
            category_version = row[3]
            print("REQUESTING cat_id:", cat_id)
            print("REQUESTING CATEGORY:", category_name)
            print("URL:", category_url)
            print('----------------------------------------------------------------')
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
            # cat=category_url.split('/')[-1]
            # category_url="https://mobile.olcha.uz/api/v2/products?page=1&category="+str(cat)
            yield scrapy.Request(
                url=category_url,
                # headers=self.headers,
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
                     "playwright": True,
                    # Wait until network is idle so the JS has loaded products
                    "playwright_page_goto_kwargs": {"wait_until": "networkidle"},
                    
                },
                dont_filter=True,
            )
        # exit()

        cursor.close()
        connection.close()

    def parse(self, response):

        
        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.meta)
        # print("STATUS:", response.text)
        print("======================================")

        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")

        print(response.url)

        product_count=response.xpath('.//p[@class="mb-8 text-sm text-muted-foreground"]/text()').get().replace('products','').strip()
        resp_data=response.xpath('.//div[@class="container-x py-16"]//a')
        # print(resp_data)
        for prd_data in resp_data:
            product_url=self.domain+prd_data.xpath('.//@href').get()
            print(product_url)
        
            yield scrapy.Request(url=product_url, callback=self.product_parse,
            meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                     "playwright": True,
                    # Wait until network is idle so the JS has loaded products
                    "playwright_page_goto_kwargs": {"wait_until": "networkidle"},
                    
                },
                dont_filter=True,)
    
        print('No more pages to scrape')
        
        cat_id = response.meta["cat_id"]
        category_url = response.meta["category_url"]
        category_table = response.meta["category_table"]

        # --------------------------------------------------
        # FINAL PRODUCT COUNT
        # --------------------------------------------------

        print("FINAL PRODUCT COUNT:", product_count, flush=True)

        # --------------------------------------------------
        # DATABASE CONNECTION
        # --------------------------------------------------

        connection = get_connection()
        cursor = connection.cursor()

        # --------------------------------------------------
        # UPDATE CATEGORY
        # --------------------------------------------------

        sql = f"""
            UPDATE {category_table}
            SET
                CurrentVersion = ?,
                ActualProductCount = ?
            WHERE SubCategoryURL = ?
        """

        values = (
            currentversion,
            product_count,
            category_url,
        )

        print("SQL QUERY:", sql, flush=True)
        print("VALUES:", values, flush=True)

        # --------------------------------------------------
        # EXECUTE UPDATE
        # --------------------------------------------------

        cursor.execute(sql, values)
        connection.commit()

        # --------------------------------------------------
        # CLOSE DATABASE
        # --------------------------------------------------

        cursor.close()
        connection.close()

    def product_parse(self,response):

        print(response.url)
        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
        print("======================================")

        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")


        print('product_parse:', response.url)
        product_url=response.url 

        title=response.xpath('.//title/text()').get()

        brand = response.xpath('.//div[@class="lg:sticky lg:top-32 self-start"]/p/text()' ).get()
        

        price_text = clean(
            response.xpath(
                ".//h1/following-sibling::div[1]//p[contains(@class,'font-display')]/text()"
            ).get()
        )
        price = None
        currency = None
        if price_text:
            digits = re.sub(r"\D", "", price_text)
            price = int(digits) if digits else None
            m = re.search(r"[A-Za-z]{3}", price_text)
            currency = m.group(0).upper() if m else None

        stock = clean(
            response.xpath("//h1/following-sibling::div[1]//span/text()").get()
        )
        # in_stock = None
        # if stock:
        #     s = stock.lower()
        #     in_stock = ("in stock" in s) and ("out" not in s)
        if stock =="In stock":
            is_available= 1 
        else:
            is_available = 2

        # "★ 5.0 · 1 review"
        rating = reviews = None
        rating_text = clean(response.xpath("//h1/following-sibling::p[1]/text()").get())
        if rating_text:
            m = re.search(r"(\d+(?:\.\d+)?)\s*·\s*(\d+)", rating_text)
            if m:
                rating, reviews = float(m.group(1)), int(m.group(2))

        sku = clean(
            response.xpath(
                "//p[contains(@class,'eyebrow') and normalize-space()='SKU']"
                "/following-sibling::p[1]/text()"
            ).get()
        )

        description = clean(
            " ".join(
                response.xpath(
                    "//p[contains(@class,'eyebrow') and normalize-space()='Description']"
                    "/following-sibling::p[1]//text()"
                ).getall()
            )
        )

        # gallery = images in the first section (left column), before "You might also love"
        imgs = response.xpath(
            "(//main//section)[1]//img/@src | (//main//section)[1]//img/@data-src"
        ).getall()
        imgs = [response.urljoin(i) for i in dict.fromkeys(i for i in imgs if i)]
        if not imgs:
            og = response.css("meta[property='og:image']::attr(content)").get()
            imgs = [og] if og else []

        img_url=imgs[0]
        multi_img='|'.join(imgs)
        
        
        # print(title)
        # print(brand)
        # print(price)
        # print(stock)
        # print(rating)
        # print(reviews)
        # print(sku)
        # print(description)
        # print(img_url)
        # print(multi_img)
        # print('-----------------------------------------------------------')

        ProductCodeName = "SKU"
        ProductCodevalue = sku

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["was_price"] = ''
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = sku
        item["ProductCodeName"] = ProductCodeName
        item["ProductCodevalue"] = ProductCodevalue
        item["is_available"] = is_available
        item['brand'] = brand
        item['rating'] = rating
        item['product_rating'] = rating
        item['product_total_ratings'] = reviews
        item['description'] = description
        item['ingredients'] = ''
        item['multiimage_url'] = multi_img
        item['qty'] = ''
        item["cat_id"] = cat_id
        item["category_name"] = category_name
        item["category_url"] = category_url
        item["currentversion"] = currentversion
        item["site_id"] = site_id
        item["site_code"] = site_code
        item["usdequal"] = usdequal
        item["category_table"] = category_table
        # item['unitprice'] = r['pricePerUnit']

        yield item






