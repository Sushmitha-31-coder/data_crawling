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

class KciksseproductsSpider(scrapy.Spider):
    name = "kciksseproducts"
    allowed_domains = ["www.kicks.se"]
    start_urls = ["https://www.kicks.se/parfym/nischparfym?doftfamilj-100041=aromatisk"]

    domine = "https://www.kicks.se"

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
        site_id = 957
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

        try:
            product_count=response.xpath('.//div[starts-with(@class, "Flex__FlexComponent-sc-")]//span/text()').get().replace('products','').replace('produkter','').strip()
        except:
            product_count=''
        print(product_count)
        url_data=response.xpath('.//div[starts-with(@class, "ProductList__Grid-sc-")]//div[starts-with(@class, "ProductItem__Wrapper-sc-")]')
        # print(url_data)  
        for urls in url_data:
            # print(urls)
            product_url=urls.xpath('.//a/@href').get()
            # print(product_url)
            if product_url :
                product_url=self.domine+str(product_url)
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
        if next_page is not None:
            yield response.follow(url=next_page, callback=self.parse,  meta={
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
            

        
        
    def product_parse(self,response):
        print('product_url:',response.url)
        product_url=response.url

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

        # product_count=response.xpath('.//div[@class="Flex__FlexComponent-sc-2su4cg-0 bnRruO Flex-sc-2su4cg-1 FlexRow-sc-5mu6ne-0]//font/text()').get().replace('products','').strip()
        # print(product_count)
        script_data=response.xpath('.//script[@type="module" and contains(text(), "document.getElementById")]/text()').get().split('Components.ProductPage, ')[-1].split('}});')[0]+"}}"
        # print(script_data)
        # exit()
        # json_data = chompjs.parse_js_object(script_data, unicode_escape=True)
        json_data=json.loads(script_data)
        # print(json_data)
        # exit()
        brand=json_data['model']['productInformation']['name']['lines'][0]['value'].replace("'",'"')
        print('brand', brand)
        title=json_data['model']['productInformation']['name']['lines'][1]['value'].replace("'",'"')
        print('title',title)
        prd_data=json_data['model']['productInformation']['variants']['sections'][0]['variants']
        for data in prd_data:
            # print(data)
            product_id=data['productId']
            print(product_id)
            try:
                size=data['name'].split(',')[0]
            except:
                size=data['name']
            print(size)
            
            product_url=self.domine+data['linkAction']['url']
            print(product_url)
            stock_info=data['unavailable']
            print(stock_info)
            if stock_info is False:
                stock='in stock'
            else:
                stock="out of stock"
            print(stock)

            price_data=data['price'].replace('kr','').replace(' ','').replace(',','.').strip()
            # price=price.replace(' ','')
            price = re.sub(r"[^\d.]", "", price_data) 
            print('price',price)

            unitprice=data['unitPrice']
            print('unitprice',unitprice)

            image=data['image']
            print(image)

        img_data=json_data['model']['productInformation']['productMedia']
        image_list = []
        for img_urls in img_data:
            try:
                multi_img=img_urls['url']
            # print(multi_img)
            except:
                multi_img=""
            if multi_img:
                image_list.append(multi_img)
        
        separated_images = "|".join(image_list)
        print(separated_images)
        

        tab_data=json_data['model']['productInformation']['productTabs']
        # print(disc)
        # exit()
        description = ""
        ingredients = ""
        for tab in tab_data:
            # 1. Scrap Description
            if tab.get('type') == 'Description':
                blocks = tab.get('content', {}).get('blockList', {}).get('blocks', [])
                if blocks:
                    description = blocks[0].get('content', '').replace("'",'"')

            # 2. Scrap Ingredients
            elif tab.get('type') == 'Ingredients':
                blocks = tab.get('content', {}).get('blocks', [])
                if blocks:
                    # Grabs the first block text which contains the raw chemical listing
                    ingredients = blocks[0].get('content', '').replace("'",'"')

        # Print Results
        print("--- DESCRIPTION ---")
        print(description)
        print("\n--- INGREDIENTS ---")
        print(ingredients)
        # exit()


        try:
            rating=json_data['model']['productInformation']['reviews']['reviewStatistics']['averageRating']
        except:
            rating=""
        try:
            no_rating=json_data['model']['productInformation']['reviews']['reviewStatistics']['reviewCount']
        except:
            no_rating=''
        print(rating,no_rating)

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = image
        item["sku"] = product_id
        item['brand']= brand
        item['rating']= rating
        item['product_rating'] = rating
        item['product_total_ratings'] = no_rating
        item['description']= description
        item['ingredients']=ingredients
        item['multiimage_url']=separated_images
        item['qty']= size
        item["cat_id"] = response.meta["cat_id"]
        item["category_name"] = response.meta["category_name"]
        item["category_url"] = response.meta["category_url"]
        item["currentversion"] = response.meta["currentversion"]
        item["site_id"] = response.meta["site_id"]
        item["site_code"] = response.meta["site_code"]
        item["usdequal"] = response.meta["usdequal"]
        item["category_table"] = response.meta["category_table"]
        item['unitprice']= unitprice
        

        yield item 




