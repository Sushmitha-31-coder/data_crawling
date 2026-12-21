import scrapy
import json
from ..items import ProductItem
import chompjs

import sys
import pyodbc
import re

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class BallangkmallProductsSpider(scrapy.Spider):
    name = "ballangkmall_products"
    allowed_domains = ["ballangkmall.com"]
    start_urls = ["https://ballangkmall.com/en/product-categories/haircare"]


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
        site_id = 1271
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

        print(response.url)

        product_count=response.xpath('.//span[@class="products__header-found"]/text()').get()
        print(product_count)
        if product_count:
            digits = re.sub(r"\D", "", product_count)   # keep digits only
            product_count = int(digits) if digits else 0

        resp_data=response.xpath('.//div[@class="col-xl-3 col-lg-4 col-md-4 col-sm-6 col-6 mb-4"]')
        for prd_data in resp_data:
            product_url=prd_data.xpath('.//a/@href').get()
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


        next_page=response.xpath('.//a[@rel="next"]/@href').get()
        print(next_page)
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

        product_url=response.url

        brand= response.xpath('.//div[@class="productDetail__description"]//strong/text()').get()
        image=response.xpath('.//div[@class="productDetail__thumbnails"]//img/@data-src').getall()
        print(image)
        multiimage_url=' | '.join(image)

        try:
            mrp_price= response.xpath('.//span[@class="productDetail__priceOld"]/text()').get().replace('$','').strip()
        except:
            mrp_price=''

        script_data=response.xpath(""".//script[@type="application/ld+json"][contains(text(), '"@type":"Product"')]/text()""").get()
        # print(script_data)
        json_data=json.loads(script_data)
        description=json_data['description']
        title=json_data['name']
        img_url=json_data['image']
        product_id=json_data['sku']
        stock=json_data['offers']['availability'].split('/')[-1]
        if stock == "InStock":
            is_available = 1
        else:
            is_available = 2 
        price=json_data['offers']['price']
        try:
            rating=json_data['aggregateRating']['ratingValue']
        except:
            rating=''
        try:
            no_of_rating=json_data['aggregateRating']['ratingCount'] 
        except:
            no_of_rating=''
        
        print(rating)
        print(no_of_rating)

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
        item['brand']= brand
        item['rating']= rating
        item['product_rating'] = rating
        item['product_total_ratings'] = no_of_rating
        item['description']= description
        item['ingredients']=''
        item['multiimage_url']=multiimage_url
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



