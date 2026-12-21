import scrapy
import json
import re
import chompjs
from ..items import ProductItem
import sys
import pyodbc
import re
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate

class MakeupstoreProductsSpider(scrapy.Spider):
    name = "makeupstore_products"
    # allowed_domains = ["makeupstore.uz"]
    start_urls = ["https://makeupstore.uz/shop/v1/categories/2419/products/?offset=0"]

    # custom_settings = {
    #     "COOKIES_ENABLED": False,        # so your 'cookie' header is sent as-is
    #     "CONCURRENT_REQUESTS": 1,
    #     "DOWNLOAD_DELAY": 0.5,
    #     "HTTPERROR_ALLOW_ALL": True,     # let callbacks see 403/202 responses
    # }
    # base_url='https://makeupstore.uz/shop/v1/categories/2419/products/'

    headers = {
        'accept': '*/*',
        'accept-language': 'ru',
        'authorization': '',
        'baggage': 'sentry-environment=production,sentry-release=1.4.12,sentry-public_key=55c57611ad9b9401c9b44527ccb7f7ca,sentry-trace_id=b41d8c4fd4fb44088f90c328587fd9a8,sentry-sampled=false,sentry-sample_rand=0.19534040669440966,sentry-sample_rate=0.01',
        'cf-ipcountry': '',
        'cloudfront-viewer-country': '',
        'priority': 'u=1, i',
        'referer': 'https://makeupstore.uz/categorys/2419/',
        'sec-ch-ua': '"Not:A-Brand";v="8", "Chromium";v="156", "Google Chrome";v="156"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'sentry-trace': 'b41d8c4fd4fb44088f90c328587fd9a8-9d87ffa6bc4ed74b-0',
        'session': 'dGWhBbStrdN1VY6qovK5PDIvDxsXQmr1yDZji3VE',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36',
        'x-forwarded-for': '140.82.201.104, 64.252.104.190',
        'x-forwarded-user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36',
        'cookie': 'abTestUserPseudoId=c783a74c-4304-4e71-bf4c-98dfb98e6c9a; _gcl_au=1.1.236610285.1793601037; _gid=GA1.2.718715829.1793601037; PHPSESSID=dGWhBbStrdN1VY6qovK5PDIvDxsXQmr1yDZji3VE; _fbp=fb.1.1793601037738.780893068594203470; accepted=true; token=; views=eNqFzk0KwyAQBeCrlFkrzDiaqJcJ%2Fi0ESUMw2YTcvXZTumo3w4P34JsLNvAXzKzR2XcKqdfnCn49WhMQzlBbiK2A7%2FtRBJxhr2HtS83gSaNm6wRse01joYxDRAHHlkMveQkdPChUkySSyA9Cj8YjwS1gNtZa9w0S82z%2BiRadntVHNIw%2FRXRjMv6Ce5BpdFPUWjEVqdMUx0ErneIsWUWXKWdksnC%2FAKGVTVc%3D; aws-waf-token=68c11ef0-cff1-4264-843c-a1937b45ba3b:BQoAc89qHR/RCAAA:jI9uWmDLY/c1cE6yYvpxrxYxTXDZ5mk/s6aAqufUzvqKQIFW2O5/+su8VZL9fBDJHVJPelHOvmZ9denGCcadbNwBN4uMTY7lERqdazT7v7/ITMCOkj2qTYHnrNOjF2mDi7H6KQh+BduIT3NPjSUvOykrjq14YtcFm5e8X/IpeiLjT4vUpPnYMWsOTrVW+8YHI+jK9gFuMWxShsVJZAoE+YuefPiJ2mP/dkK8U+MqAMVdRPmdtAo75/so/Nzf+66kzkuMYNysOvguwmlVzZstPhHYgl02PhCxiWQzjA==; checkout_expected_session_id=dGWhBbStrdN1VY6qovK5PDIvDxsXQmr1yDZji3VE; _dc_gtm_UA-215319820-1=1; _ga=GA1.1.1688177641.1793601037; _gat_UA-215319820-1=1; _ga_9Z2PF8PSPV=GS2.1.s1793681605$o4$g1$t1793683691$j58$l0$h1645357299',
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
        site_id = 1107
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
            category_url=category_url+"products/?offset=0"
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
        json_data = json.loads(response.text)
    
        meta = response.meta
        cat_id = meta["cat_id"]
        category_name = meta["category_name"]
        category_url = meta["category_url"]
        currentversion = meta["currentversion"]
        site_id = meta["site_id"]
        site_code = meta["site_code"]
        usdequal = meta["usdequal"]
        category_table = meta["category_table"]
    
        total = json_data.get("total", 0)
        product_count = total
        products = json_data.get("products", [])
        per_page = json_data.get("perPage") or len(products)
    
        base_meta = {
            "cat_id": cat_id,
            "category_name": category_name,
            "category_url": category_url,
            "currentversion": currentversion,
            "site_id": site_id,
            "site_code": site_code,
            "usdequal": usdequal,
            "category_table": category_table,
            "product_count": product_count,
        }
    
        # ---------------- PRODUCTS ----------------
        for url_data in products:
            if "brand" in url_data:
                price = url_data.get("price", {}).get("current")
                if price:
                    product_url = "https://makeupstore.uz/shop/v1/products/" + str(url_data["id"])
                    print(product_url)
                    yield scrapy.Request(
                        url=product_url,
                        headers=self.headers,
                        callback=self.product_parse,
                        meta=dict(base_meta),
                        dont_filter=True,
                    )
    
        # ---------------- PAGINATION ----------------
        # Robust offset parsing (works even if offset is not the last param / missing)
        parsed = urlparse(response.url)
        qs = parse_qs(parsed.query)
        current_offset = int(qs.get("offset", [0])[0])
        next_offset = current_offset + per_page
    
        if products and per_page and next_offset < total:
            qs["offset"] = [str(next_offset)]
            new_query = urlencode({k: v[0] for k, v in qs.items()})
            next_url = urlunparse(parsed._replace(query=new_query))
    
            yield response.follow(
                url=next_url,
                headers=self.headers,
                callback=self.parse,
                meta=dict(base_meta),
                dont_filter=True,
            )
            return
    
        # ---------------- LAST PAGE: UPDATE CATEGORY ----------------
        print("No more pages to scrape")
        print("FINAL PRODUCT COUNT:", product_count, flush=True)
    
        sql = f"""
            UPDATE {category_table}
            SET
                CurrentVersion = ?,
                ActualProductCount = ?
            WHERE SubCategoryURL = ?
        """
        values = (currentversion, product_count, category_url.strip())
    
        print("SQL QUERY:", sql, flush=True)
        print("VALUES:", values, flush=True)
    
        connection = None
        try:
            connection = get_connection()
            cursor = connection.cursor()
            cursor.execute(sql, values)
            print("ROWS UPDATED:", cursor.rowcount, flush=True)  # 0 => URL mismatch
            connection.commit()
            cursor.close()
        except Exception as e:
            self.logger.error(f"Category update failed for {category_url}: {e}")
            if connection:
                connection.rollback()
        finally:
            if connection:
                connection.close()

        
    def product_parse(self, response):
        print('product_url', response.url)
        json_data=json.loads(response.text)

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

        # print(json_data)
        product_url=response.url
        product_id=json_data['id']
        print(product_id)
        title=json_data['title']
        characteristics = json_data['characteristics'][0]['content']
        description=json_data['plainTextDescription']+" "+str(characteristics)
        img_url=json_data['media'][0]['url']
        rating=json_data['rating']['average']
        no_of_rating=json_data['rating']['total']
        stock=json_data['inStock']
        if stock is True:
            is_available = 1
        else:
            is_available = 2
        price=json_data['price']['current']
        try:
            mrp_price=json_data['price']['old']
        except:
            mrp_price=""
        brand=json_data['analytics']['brand']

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
