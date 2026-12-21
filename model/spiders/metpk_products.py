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

class MetpkProductsSpider(scrapy.Spider):
    name = "metpk_products"
    allowed_domains = ["www.metro-online.pk"]
    start_urls = ["https://www.metro-online.pk"]


    
    headers={
        'accept':'application/json, text/plain, */*',
        'accept-language':'en-US,en;q=0.9',
        'ares-last-signal-flush':'0.9670893667900615',
        'authorization':'B?earer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySUQiOjE1MDgyMjgyNTMsImd1ZXN0SUQiOiJnX2U3NWEzMDc1YzFkMTk4YzU5NTliZjMyMTk4NGFiMjYwIiwiaXNHdWVzdCI6dHJ1ZSwiaXNTdXBlckFkbWluIjpmYWxzZSwianRpIjoiMjEzZDg0ZDYyYzA3Njk3ZGI1ZGQzMDlkMmIwOTY2Y2IiLCJpYXQiOjE3OTYwMTU2MjUsImV4cCI6MTc5ODYwNzYyNX0.HZmbTsFUjrPVeOihpvHYyn4aq-4Z2gNNlEXXoxg4sKo',
        'bdz-playback-state':'1796015712357_5487474385691',
        'cookie':'nav_ticker_message=Metro%20Electronics%20Gala%202026%20is%20LIVE\u0021%20Enjoy%20up%20to%2040%25%20OFF%20on%20your%20favorite%20products\u0021%20%F0%9F%8E%89; _gcl_au=1.1.1778549294.1796015626; _ga=GA1.1.25631454.1796015626; _fbp=fb.1.1796015626294.627717820454965384; _clck=1tzjo7o%5E2%5Egbl%5E0%5E2525; __dn_a=H4sIAAAAAAAACgXBOQ5DMQgFwLu82kiA8YJvw7exlCJVyih3z8wXLyyEVOk1hSz9kGmd5HyN9Bl1TNURPVBwsJA8691uFDmVrF4j9%2BvU55PdcoyjioKNBRR8sNBui51HSIKZjLlRNGvkPbj2LW5xUfDGkt8f4Kz9RI8AAAA%3D; guest_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySUQiOjE1MDgyMjgyNTMsImd1ZXN0SUQiOiJnX2U3NWEzMDc1YzFkMTk4YzU5NTliZjMyMTk4NGFiMjYwIiwiaXNHdWVzdCI6dHJ1ZSwiaXNTdXBlckFkbWluIjpmYWxzZSwianRpIjoiMjEzZDg0ZDYyYzA3Njk3ZGI1ZGQzMDlkMmIwOTY2Y2IiLCJpYXQiOjE3OTYwMTU2MjUsImV4cCI6MTc5ODYwNzYyNX0.HZmbTsFUjrPVeOihpvHYyn4aq-4Z2gNNlEXXoxg4sKo; __dn_support_check__=; _clsk=1wi004a%5E1796015703297%5E4%5E1%5En.clarity.ms%2Fcollect; _ga_LTXCEPCSFJ=GS2.1.s1796015625$o1$g1$t1796015712$j42$l0$h569559462',
        'platform':'web',
        'priority':'u=1, i',
        'referer':'https://www.metro-online.pk/category/grocery/snacks/biscuits-and-wafers',
        'sec-ch-ua':'"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',
        'x-client-sent-at':'1796015712363'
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
        site_id = 1005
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
                    
                },
                dont_filter=True,
            )
        # exit()

        cursor.close()
        connection.close()

    def parse(self, response):
        print(response.url)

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

        json_data=json.loads(response.text)
        # print(json_data)

        try:
            product_count=json_data['total']
        except:
            product_count=""

        if "data" in json_data:
            # Assumes json_data['data'] is a list of product dicts
            products = json_data['data']
        else:
            # Flatten the products from every child category
            products = [
                product
                for child in json_data.get('children', [])
                for product in child.get('products', [])
            ]

        for k in products:
            product_id = k['variant_product_code_app']
            product_url = "https://www.metro-online.pk/detail/" + str(product_id)
            print(product_url)

            yield scrapy.Request(url=product_url, headers=self.headers, callback=self.product_parse, 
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

        next_page=json_data['nextPage']
        if next_page is not None:
            next_page_url=response.url.split('page=')[0]+"page="+str(next_page)
            print(next_page_url)
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse,  meta={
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
        print('product_url:',response.url)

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

        script_data=response.xpath('.//script[@id="product-jsonld"]/text()').get()
        js_data=json.loads(script_data)
        title=js_data['name']
        description=js_data['description']
        price=js_data['offers']['price']
        stock=js_data['offers']['availability'].split('/')[-1]
        img_url=js_data['image']
        product_id=js_data['sku']
        brand=js_data['brand']['name']
        product_url=js_data['offers']['url']

        item = ProductItem()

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
