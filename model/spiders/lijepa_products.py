import re
import json
import scrapy
import pyodbc
from urllib.parse import urlparse

from ..items import ProductItem
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate

class LijepaProductsSpider(scrapy.Spider):
    name = "lijepa_products"
    allowed_domains = ["www.lijepa.hr"]
    start_urls = ["https://www.lijepa.hr/za-zene_k1/make-up_k1411/"]

    domain="https://www.lijepa.hr"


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
        site_id = 1080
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


    def parse(self, response):
        print(response.url)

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

        product_count=''

        reps_data=response.xpath('.//div[@class="row catalog-row"]//div[@class="col-xl-3 col-md-4 col-xxs-6"]')
        for prd_data in reps_data:
            product_url=self.domain+prd_data.xpath('.//a/@href').get()
            print(product_url)

            
            # a_data=prd_data.xpath('.//a/@data-tracking-click').get()
            # try:
            #     json_data=json.loads(a_data)
            # except:
            #     json_data=''
            # print(json_data)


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
                dont_filter=True,
            )
            


        next_page=response.xpath('.//a[@class="btn btn-pager btn-pager-next"]/@href').get()
        print(next_page)
        if next_page:
            try:
                next_page_url=response.url.split('?page')[0]+str(next_page)
            except:
                next_page_url=response.url+str(next_page)
            print(next_page_url)
            yield response.follow(url=next_page_url, callback=self.parse,meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    "product_count": product_count
                    
                    
                },)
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


        title=response.xpath('.//div[@class="container product-container"]//h2[@class="h1 product-title-resp"]/text()').get().strip()
        print(title)
        product_url=response.url
        print(product_url)
        img_url='https://www.lijepa.hr'+response.xpath('.//a[@class="img-overlay"]/img/@src').get()
        print(img_url)

        data=response.xpath('.//div[@class="variations-shade variations-shade- "]').get()
        if data:
            price=response.xpath('.//div[@class="variations-shade variations-shade- "]/@data-price').get().replace(',','.').replace('€','').strip()
            print(price)
            unit_price=response.xpath('.//div[@class="variations-shade variations-shade- "]/@data-price-unit-var').get()#.replace(',','.').replace('€','').strip()
            print(unit_price)
        
            description=response.xpath('.//div[@class="variations-shade variations-shade- "]/@data-description').get()
            print(description)
            product_id=response.xpath('.//div[@class="variations-shade variations-shade- "]/@data-variation-id').get()
            print(product_id)
        else:
            price=response.xpath('.//div[@class="variation-price"]//p[@class="price-final"]/text()').get().replace(',','.').replace('€','').strip()
            unit_price=response.xpath('.//div[@class="variation-price"]//p[@class="price-unit"]/text()').get()
            mrp_price=response.xpath('.//div[@class="variation-price"]//p[@class="price-common"]/text()').get()
            if mrp_price:
                mrp_price=mrp_price.replace(',','.').replace('€','').strip()
            description=response.xpath('.//div[@class="variations-row  variations-row-wrapper"]/@data-gpsr-tab-content').get()
            product_id=response.xpath('.//div[@class="variations-row  variations-row-wrapper"]/@data-variation-id').get()
        print('===================================================================')

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item['brand']= ''
        # item['rating']= ''
        # item['product_rating'] = ''
        # item['product_total_ratings'] = ''
        item['description']= description
        # item['ingredients']=ingredients
        item['multiimage_url']=''
        # item['qty']= size
        item["cat_id"] = response.meta["cat_id"]
        item["category_name"] = response.meta["category_name"]
        item["category_url"] = response.meta["category_url"]
        item["currentversion"] = response.meta["currentversion"]
        item["site_id"] = response.meta["site_id"]
        item["site_code"] = response.meta["site_code"]
        item["usdequal"] = response.meta["usdequal"]
        item["category_table"] = response.meta["category_table"]
        item['unitprice']= unit_price

        yield item
        