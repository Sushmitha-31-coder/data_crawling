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

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class BloombeautyProductsSpider(scrapy.Spider):
    name = "bloombeauty_products"
    allowed_domains = ["bloombeauty.uz"]

    # Works for plain category URLs and for filtered sub-category URLs
    start_urls = [
        "https://bloombeauty.uz/en/catalog/parfyumeriya",
        "https://bloombeauty.uz/en/catalog/makiyazh?page=1&brands=%5B%5D&price_from&price_to&sort&categories=%5B%5D&filterUrls=%5B%22f5e4e6ba-1c53-6f96-fb0b-fc45fd0b16d5%22%5D&discountPercent=%5B%5D",
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,
        # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        # "ZYTE_API_KEY": "ef9eec76a1304f0b850ecb48b79afc8e",
        # # "ZYTE_API_KEY" : "4aedf7271b094e2eba18ba9c2ab87eda",
        # "DOWNLOADER_MIDDLEWARES": {
        #     "model.middlewares.ModelDownloaderMiddleware": 543,
        # },
    }
    handle_httpstatus_list = [429, 403, 503] 
    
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
        site_id = 1053
        print('-----------------------------------------------------')
        print(site_id)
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
                    
                },
                dont_filter=True,
            )
        # exit()

        cursor.close()
        connection.close()

    max_pages = 500  # safety cap so a bug can never loop forever

    @staticmethod
    def with_page(url, page):
        """Return the same URL with only the `page` parameter changed (all other params kept)."""
        parts = urlparse(url)
        params = [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k != "page"
        ]
        params.insert(0, ("page", str(page)))
        return urlunparse(parts._replace(query=urlencode(params)))

    def parse(self, response, page=1, prev_urls=frozenset(), product_count=0):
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

        urls = []
        for prd in response.xpath('.//div[@class="tw:flex-[0_0_50%] tw:max-w-[50%] tw:md:flex-[0_0_33.333333%] tw:md:max-w-[33.333333%] tw:lg:flex-[0_0_25%] tw:lg:max-w-[25%] tw:max-md:px-1.5 tw:relative tw:w-full tw:px-[15px]"]'):
            href = prd.xpath(".//a/@href").get()
            print(href)
            if href:
                urls.append(response.urljoin(href))

        # Stop when the page is empty, or the site repeats the previous page
        new_urls = [u for u in urls if u not in prev_urls]
        if not new_urls or page >= self.max_pages:
            print("Last page reached:", response.url, "(page", page, ")")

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
            return

        product_count += len(new_urls)

        for product_url in new_urls:
            yield scrapy.Request(url=product_url, callback=self.product_parse, meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    "product_count": product_count
                },
                dont_filter=True,)

        # Next page: same URL, only page=N+1
        yield response.follow(
            self.with_page(response.url, page + 1),
            callback=self.parse,
            cb_kwargs={"page": page + 1, "prev_urls": frozenset(urls), "product_count": product_count},
            meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                },
                dont_filter=True,)
        

    
    def product_parse(self, response):
        print('product_url:', response.url)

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


        script_data=response.xpath('.//script[@data-hid="product-schema"]/text()').get()
        json_data=json.loads(script_data)
        
        title=json_data['name']
        description=json_data['description']
        product_id=json_data['sku']
        brand=json_data['brand']['name']
        img_url=json_data['image'][0]
        product_url=json_data['offers']['url']
        price=json_data['offers']['price']/100
        stock=json_data['offers']['availability'].split('/')[-1]
        if stock == "InStock":
            is_available = 1
        else:
            is_available = 2
        try:
            qty=json_data['additionalProperty'][0]['value']
        except:
            qty=""

        print(title)
        
        print(description)
        print(product_id)
        print(brand)
        print(img_url)
        print(product_url)
        print(price)
        print(stock)
        print(qty)
        print('============================================================================')

        item = ProductItem()
        item["is_available"] = is_available
        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item['brand']= brand
        item['rating']= ''
        item['product_rating'] = ''
        item['product_total_ratings'] = ''
        item['description']= description
        item['ingredients']=''
        item['multiimage_url']=''
        item['qty']= qty
        item["cat_id"] = response.meta["cat_id"]
        item["category_name"] = response.meta["category_name"]
        item["category_url"] = response.meta["category_url"]
        item["currentversion"] = response.meta["currentversion"]
        item["site_id"] = response.meta["site_id"]
        item["site_code"] = response.meta["site_code"]
        item["usdequal"] = response.meta["usdequal"]
        item["category_table"] = response.meta["category_table"]
        # item['unitprice']= unitprice
        

        yield item 


