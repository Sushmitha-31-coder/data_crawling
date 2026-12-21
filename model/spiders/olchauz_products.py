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

class OlchauzProductsSpider(scrapy.Spider):
    name = "olchauz_products"
    # allowed_domains = ["olcha.uz"]
    start_urls = ["https://mobile.olcha.uz/api/v2/products?page=1&per_page=24&category=tekhnika-dlya-krasoty"]
    handle_httpstatus_list = [429, 403, 503] 

    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language':'en-US,en;q=0.9',
        'cookie':'auth.strategy=laravelPassport; _ym_uid=1794832421653033646; _ym_d=1794832421; _fbp=fb.1.1794832421062.423871061862631902; _ga=GA1.1.11822604.1794832423; cart-key-v3=0K8rTwFErb5pwQBq1794832424; favorites=%5B%5D; mdd=0; olc_vid=32a78b5e-b1cf-4420-95de-c984260c3e06; cart-products-v3=%5B%7B%22product_id%22%3A601347%2C%22qty%22%3A1%2C%22store_id%22%3A27595%7D%5D; cf_clearance=CvzwZYV3T0h3meTGqWkYqFJqdu4wCGPVaFCnG-ylM9w0dcugCOlDcHJxOyok8o5Ct3yYMeR3xvEJSkOsmWsGviixqxZwVVH_0qAr7sAsTY-5pmdYkW3ygz0Bb4Fp_a1X3DLoKIyqddWSBc_DiffkjbDvyPYJtRPW30-Tto3CoUNguFzo96B_JL591C_JlRxOO49IyE93__k-zAJE1XgZRAIg3Ut_jOVWKJPXRlMoheKI4hKsQrNs39wpq6a-M8yXm27rbpQVbZIz86NlhzkedZlJc2SycURBNzj7X4LnDx8M7CTZ4lWTwZqgDRP8VhjdEEcOiE-QoHw9cKX9LIuZ_oO8kp93VB3toSrHkRRCwrASoU98C4I3CyYdm8e3SA; _gcl_au=1.1.293284987.1794832423.-.-.1794832423.542263107.1794832423.1794907658; _ga_F4K4JG6T7V=GS2.1.s1794907650$o4$g1$t1794907658$j52$l0$h0; _ym_isad=2; _ga_WWL2RT6W7N=GS2.1.s1794907650$o4$g1$t1794907658$j52$l0$h0',
        'priority':'u=0, i',
        'sec-ch-ua':'"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
        'sec-ch-ua-arch':'"x86"',
        'sec-ch-ua-bitness':'"64"',
        'sec-ch-ua-full-version':'"157.0.8103.39"',
        'sec-ch-ua-full-version-list':'"Not-A.Brand";v="99.0.0.0", "Google Chrome";v="157.0.8103.39", "Chromium";v="157.0.8103.39"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-model':'""',
        'sec-ch-ua-platform':'"Windows"',
        'sec-ch-ua-platform-version':'"19.0.0"',
        'sec-fetch-dest':'document',
        'sec-fetch-mode':'navigate',
        'sec-fetch-site':'none',
        'sec-fetch-user':'?1',
        'upgrade-insecure-requests':'1',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36'}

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
        site_id = 1165  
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
            cat=category_url.split('/')[-1]
            category_url="https://mobile.olcha.uz/api/v2/products?page=1&category="+str(cat)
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

        json_data=json.loads(response.text)
        product_count=json_data['data']['paginator']['total']
        
        prd_data=json_data['data']['products']
        for data in prd_data:
            product_id=data['id']
            print(product_id)
            title=data['name']
            product_url='https://olcha.uz/ru/product/view/'+data['alias']
            inStock=data['inStock']
            if inStock is False:
                is_available = 1
            else:
                is_available = 2
            qty = data['quantity']
            price=data['discount_price']
            img_url=data['main_image']
            image="|".join(data['images'])
            # print(image)
            rating=data['comments_rating']
            no_of_rating=data['comments_count']

            description=title +" with "+str(product_id)
            print('--------------------------------------------------------')


            ProductCodeName = "SKU"
            ProductCodevalue = product_id

            item = ProductItem()

            item["title"] = title
            item["price"] = price
            item["was_price"] = ''
            item["link"] = product_url
            item["img"] = img_url
            item["sku"] = product_id
            item["ProductCodeName"] = ProductCodeName
            item["ProductCodevalue"] = ProductCodevalue
            item["is_available"] = is_available
            item['brand']= ''
            item['rating']= rating
            item['product_rating'] = rating
            item['product_total_ratings'] = no_of_rating
            item['description']= description
            item['ingredients']=''
            item['multiimage_url']=image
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

        
        next_page=json_data['data']['paginator']['next_page_url']
        if next_page:
            cat=response.url.split('&category=')[-1]
            next_page_url=next_page+"&category="+str(cat)
            print(next_page_url)
            
            # print('--------------------------------------------------------')
            yield response.follow(url=next_page_url, callback=self.parse, meta={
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
    
 
            


