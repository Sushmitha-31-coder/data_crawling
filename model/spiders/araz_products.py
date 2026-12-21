import scrapy
import json
from ..items import ProductItem
import chompjs
from scrapy import Selector
import sys
import pyodbc
import re
from scrapy_playwright.page import PageMethod

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class ArazProductsSpider(scrapy.Spider):
    name = "araz_products"
    # allowed_domains = ["www.arazmarket.az","b7x9kq.arazmarket.az"]
    start_urls = ["https://b7x9kq.arazmarket.az/api/products/category/yuyucu-vasiteler-362?page=3"]
    domain="https://www.arazmarket.az"


    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language':'en-US,en;q=0.9',
        'cache-control':'max-age=0',
        'cookie':'uid=53e45540-6744-4a21-9ae8-80209a0fb31b; _gcl_au=1.1.1357364873.1792056904; _ga=GA1.1.481231803.1792056904; __livechat_id=ad796b67-5514-47e9-96cf-768a6134cb3d; _fbp=fb.1.1792056904552.8540993567600383; _ga_WLE0E1J6TW=GS2.1.s1792062548$o2$g1$t1792066184$j60$l0$h0',
        'priority':'u=0, i',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'document',
        'sec-fetch-mode':'navigate',
        'sec-fetch-site':'same-origin',
        'sec-fetch-user':'?1',
        'upgrade-insecure-requests':'1',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36'}
    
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
        site_id = 1037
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

            category_url=category_url.replace('https://www.arazmarket.az/az/categories',"https://b7x9kq.arazmarket.az/api/products/category")
            print(category_url)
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
        product_count=json_data['data']['pagination']['total']
        prd_data=json_data['data']['products']
        for data in prd_data:
            title=data['title']
            product_url='https://www.arazmarket.az/az/products/'+data['slug']
            product_id=data['barcode']
            price=data['discount_price']
            mrp_price=data['sales_price']
            brand=data['is_araz_brand']
            img_url=data['images'][0]
            description= title+" with "+str(product_id)
            

        # resp_data=response.xpath('.//div[@class="products-card_card__UW0fA"]')
        # for url_data in resp_data:
        #     product_url=self.domain+url_data.xpath('.//a/@href').get()
            print(product_url)
        #     img_url='https:'+url_data.xpath('.//img[@data-nimg="fill"]/@src').get()
            print(img_url)
        #     try:
        #         product_id=img_url.split('.webp')[0].split('.png')[0].split('products%2F')[-1]
        #     except:
        #         product_id=img_url.split('.webp')[0].split('products%2F')[-1]
            print(product_id)
        #     title=url_data.xpath('.//div[@class="products-card_text_body__G1sbh"]/h2/text()').get()
            print(title)

        #     price = url_data.xpath('.//div[contains(@class, "products-card_price")]/span/text()').get()
        #     price = price.strip() if price else None
            print('price;',price)

        #     # STEP 4: old price -> text of <del>
        #     mrp_price = url_data.xpath('.//div[contains(@class, "products-card_price")]/del/text()').get()
        #     mrp_price = mrp_price.strip() if mrp_price else None
            print('mrp_price;',mrp_price)
            print('----------------------------------------------------')
        #     description= title+" with "+str(product_id)


            item = ProductItem()

            item["title"] = title
            item["price"] = price
            item["link"] = product_url
            item["img"] = img_url
            item["sku"] = product_id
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

        next_page=json_data['data']['pagination']['next_page_url']
        if next_page is not None:

            yield response.follow(next_page,headers=self.headers ,callback=self.parse,meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    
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