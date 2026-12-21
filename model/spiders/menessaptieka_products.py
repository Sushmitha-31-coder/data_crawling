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

class MenessaptiekaProductsSpider(scrapy.Spider):
    name = "menessaptieka_products"
    allowed_domains = ["e-menessaptieka.lv"]
    start_urls = ["https://e-menessaptieka.lv/c/vitamini-un-mineralvielas/vitamini/c-vitamins?page=1"]

    domain="https://e-menessaptieka.lv"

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
        site_id = 1112
        print('-----------------------------------------------------')
        print(site_id)
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        product_table = site["product_table"]
        archive_table = site["archive_table"]
        # archive_table = f"{site_code}_Products_Archive"
        print(category_table)
        product_table=product_table+"_Temp"
        print(product_table)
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
        sql = f"SELECT  SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion FROM {category_table} WITH (NOLOCK) WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"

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
            category_url=category_url+"?page=1"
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


    def parse(self, response):

        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")

        product_count=response.xpath('.//div[@data-test="products-total"]/text()').get()
        if product_count:
            product_count=product_count.replace('(','').replace(')','').strip()

        print(response.url)
        reps_data=response.xpath('.//div[@class="mb-md-2 product-list-item col-sm-4 col-md-3 col-6 new-design product-list-item-even"]')
        # print(reps_data)
        for url_data in reps_data:
            try:
                product_url=self.domain+url_data.xpath('.//a/@href').get()
            except:
                product_url=''
            print(product_url)
            if product_url:
                yield scrapy.Request(url=product_url,  callback=self.product_parse, 
                    meta={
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
        print('--------------------------------------------------------------------')
        
        if reps_data:
            base_url=response.url.split('?page=')[0]
            page_no=response.url.split('?page=')[-1]
            next_page_no=int(page_no)+1
            next_url_page=str(base_url)+"?page="+str(next_page_no)
            print(next_url_page)
            yield response.follow(url=next_url_page, callback=self.parse, meta={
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

        try:
            script_data=response.xpath('.//script[starts-with(@data-hid,"nuxt-jsonld--")]/text()').get()
            # print(script_data)
            json_data=json.loads(script_data)
            rating=json_data['@graph'][1]['aggregateRating']['ratingValue']
            no_of_rating=json_data['@graph'][1]['aggregateRating']['reviewCount']
        except:
            rating=''
            no_of_rating=''
        product_url=response.url
        product_id=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="product_id"]/text()').get().strip()
        print(product_id)
        title=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="name"]/text()').get().strip()
        img_url=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="image_url"]/text()').get().strip()
        stock=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="availability"]/text()').get().strip()
        if stock == "InStock":
            is_available = 1
        else:
            is_available = 2
        brand=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="brand"]/text()').get().strip()
        price=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="price"]/text()').get().strip()
        mrp_price=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="list_price"]/text()').get().strip()
        description=response.xpath('.//div[@class="nosto_product d-none"]//span[@class="description"]/text()').get().strip()

        print(title)
        print(description)
        print(img_url)
        print(rating)
        print(no_of_rating)

        print(stock)
        print(price)
        print(mrp_price)
        print(brand)
        print('-------------------------------------------------------------------')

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



        
        
