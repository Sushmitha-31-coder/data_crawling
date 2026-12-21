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

class BeautyboxjoProductsSpider(scrapy.Spider):
    name = "beautyboxjo_products"
    allowed_domains = ["beautyboxjo.com"]
    start_urls = ["https://beautyboxjo.com/collections/makeup-cheek"]

    
    domain = "https://beautyboxjo.com"
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en-US,en;q=0.9",
        "cookie": 'localization=JO; _shopify_essential=:AaEV2hGBAAEAd_eBQRqoSggwvL7Dx86wt_FS-s_msx4FqMu6mj7KDfUao64awerIEYJKi2UabTILXNn6-Ja6hVkQkLw:; _shopify_analytics=:AaEV2hG_AAEAwU0_NiG-PwypMh-nvC1-bniz1RkFEWKlJK_rJADAiAzNpOc3ESbpGFpfnIYRa0Pptwf2T0eNUZnkNf0:; _shopify_marketing=:AaEV2hG_AAEAYwfcir_2aQD1UxDD5_Ox9ckMfqRPwRijR65Z0IE2NyG6KSKL1WgzTxi1XbCFPOXRrSv7wlsR2BvkhsA:; shoply_session_id=2026-10-07-15-42-56-87022763; _ga=GA1.1.1286417434.1791367977; _gcl_au=1.1.2110787902.1791367977; cart=hWNHgvXfW8uhZm42SjWq2yuK%3Fkey%3D91f8d26c58de3dc3f9460aa453274459; _fbp=fb.1.1791367977731.588898143264330791; shopify_client_id=40cc8924-1002-421a-b12b-61c997912449; __kla_id=eyJjaWQiOiJZVGMyWTJNMk1EY3RPRFV5TUMwME1qYzNMVGc0T0RrdFpEZzJaR0V4T1RGa1ptRXoifQ==; _shopify_cmp=3.AMPS_INMH_f_f_tS9XjS1eTWibb7xGiGeMyw_%7B%7D%23e518bbe1-2cae-4c4d-bbff-04df04469bd9-1794373943; _clck=15y6h85%5E2%5Egb2%5E0%5E2471; i18next=en; _ga_85TK4RBC8N=GS2.1.s1794373943$o5$g1$t1794374581$j60$l0$h0; _ga_QH876W6QHM=GS2.1.s1794373943$o5$g1$t1794374582$j59$l0$h0; _ga_7RQJXTXCN4=GS2.1.s1794373943$o5$g1$t1794374582$j59$l0$h0; _clsk=ineu5p%5E1794374583344%5E3%5E1%5Eo.clarity.ms%2Fcollect',
        "priority": "u=0, i",
        "sec-ch-ua": '"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
    }
    
    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,
        # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "a50e118938824ee7bc1fa1fd743357c0",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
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
        site_id = 1140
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
        print(response)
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
        resp_data=response.xpath('.//ul[@id="product-grid"]//li[@class="grid__item"]')
        for url_data in resp_data:
            product_url=self.domain+url_data.xpath('.//a/@href').get()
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
                    "product_count": product_count
                    
                    
                },
                dont_filter=True,
            )

        next_page=response.xpath('.//link[@rel="next"]/@href').get()
        if next_page:
            next_page_url=self.domain+next_page
            print(next_page_url)
            yield response.follow(url=next_page_url, callback=self.parse,  meta={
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



        rating=response.xpath('.//div[@class="jdgm-prev-badge"]/@data-average-rating').get()
        no_of_rating=response.xpath('.//div[@class="jdgm-prev-badge"]/@data-number-of-reviews').get()
        description=response.xpath('.//meta[@name="description"]/@content').get()
        script_data=response.xpath('.//script[@id="productVariants"]/text()').get()
        json_data=json.loads(script_data)
        # print(json_data)
        for data in json_data:
            product_id=data['id']
            sku= data['sku']
            try:
                img_url='https:'+data['featured_image']['src']
            except:
                img_url=response.xpath('.//div[@class="focus-inset product__media media media--transparent global-media-settings"]/img/@src').get()
            if img_url:
                img_url='https:'+img_url.replace('https:https:','https:')
            stock=data['available']
            if stock is True:
                is_available=1
            else:
                is_available=2
            title=data['name']
            price=data['price']/100
            mrp_price=data['compare_at_price']
            if mrp_price is not None:
                mrp_price=mrp_price/100
            product_url=response.url.split('?variant')[0]+"?variant="+str(product_id)

            print(product_id)
            print(description)
            print(title)
            print(product_url)
            print(price)
            print(mrp_price)
            print(img_url)
            # print(multi_img)
            print(rating)
            print(no_of_rating)
            print(sku)
            # print(brand)
            print(product_url)
            

        # print('--------------------------------------------')

            ProductCodeName = "SKU"
            ProductCodevalue = sku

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





