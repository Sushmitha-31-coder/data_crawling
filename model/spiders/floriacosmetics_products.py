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

class FloriacosmeticsProductsSpider(scrapy.Spider):
    name = "floriacosmetics_products"
    allowed_domains = ["floriacosmetics.com"]
    start_urls = ["https://floriacosmetics.com/haircare"]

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
        site_id = 1228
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




    def parse(self, response):
        print(response.url)

        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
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

        product_count=''

        reps_data=response.xpath('.//ul[@class="products columns-4 mobile-column-2 style-2"]//li')
        for prd_data in reps_data:
            product_url=prd_data.xpath('.//h2[@class="entry-name woocommerce-loop-product__title"]/a/@href').get()
            print(product_url)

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
                dont_filter=True,
            )
        # print('-------------------------------------------------')
        

        next_page= response.xpath('.//link[@rel="next"]/@href').get()
        # print(next_page)
        if next_page:
            yield response.follow(url=next_page, callback=self.parse, meta={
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
                dont_filter=True,
            )

        else:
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
            
    
    def product_parse(self, response):
        print(response.url)
        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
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


        script_data=response.xpath('.//script[@class="rank-math-schema"]/text()').get()
        # print(script_data)
        product_url=response.url
        print(product_url)
        mrp_price = response.xpath('.//div[@class="product-price-wrapper"]//span[@class="woocommerce-Price-amount amount"]/text()').get()
        print(mrp_price)
        description=response.xpath('.//div[@id="tab-description"]//p/text()').get()
        print(description)
        json_data=json.loads(script_data)
        js_data=json_data['@graph']
        for data in js_data:
            if data["@type"] == "Product":
                title=data['name']
                print(title)
                if "sku" in data:
                    product_id=data['sku']
                else:
                    product_id=title.replace(' ','-')
                print(product_id)
                img_url=data['image'][0]['url']
                print(img_url)
                price=data['offers']['price']
                print(price)
                stock=data['offers']['availability'].split('/')[-1]
                if stock =="InStock":
                    is_available= 1
                else:
                    is_available=2

            
                ProductCodeName = "SKU"
                ProductCodevalue = product_id

                item = ProductItem()

                item["title"] = title
                item["price"] = price
                item["was_price"] = mrp_price
                item["link"] = product_url
                item["img"] = img_url
                item["sku"] = product_id
                item["ProductCodeName"] = ProductCodeName
                item["ProductCodevalue"] = ProductCodevalue
                item["is_available"] = is_available
                item['brand']= ''
                item['rating']= ''
                item['product_rating'] = ''
                item['product_total_ratings'] = ''
                item['description']= description
                item['ingredients']=''
                item['multiimage_url']=''
                item['qty']= ''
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

                







