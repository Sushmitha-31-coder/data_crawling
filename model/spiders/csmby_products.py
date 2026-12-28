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

class CsmbyProductsSpider(scrapy.Spider):
    name = "csmby_products"
    start_urls = ["https://cosmobest.by/en/lico/kremy_dnevnye/?page=1"]

    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language':'en-US,en;q=0.9',
    'cookie':'language=en-gb; language_url=en; remarketing_cid=49471f02-10ec-4e43-aeb6-b5749f807b67; first_referrer=Direct; last_referrer=Direct; _ga=GA1.1.1818450409.1796385337; _gcl_au=1.1.768726533.1796385338; _fbp=fb.1.1796385338780.891085803974526059; PHPSESSID=099c9cb0801b757535a3f610ac659c88; default=91e56c80655ac281b0960c3dbc41ffd7; prmn_fias=506855; currency=ILS; prmn_currency=ILS; socnetauth2_from_page=account; remarketing_ga4_cid=s1798005954%24o4%24g1%24t1798007157%24j59%24l0%24h0; socnetauth2_lastlink=https%3A%2F%2Fcosmobest.by%2Fen%2Flico%2Fkremy_dnevnye%2F; telegram_state=telegram_socnetauth2_335027942; _ga_FCRPGHSBWB=GS2.1.s1798005954$o4$g1$t1798007281$j46$l0$h100989135',
    'priority':'u=0, i',
    'sec-ch-ua':'"Google Chrome";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
    'sec-ch-ua-mobile':'?0',
    'sec-ch-ua-platform':'"Windows"',
    'sec-fetch-dest':'document',
    'sec-fetch-mode':'navigate',
    'sec-fetch-site':'none',
    'sec-fetch-user':'?1',
    'upgrade-insecure-requests':'1',
    'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'}

    # async def start(self):
    #     url="https://cosmobest.by/en/lico/kremy_dnevnye/?page=1"
    #     yield scrapy.Request(url=url, headers=self.headers, callback=self.parse)
        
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
        site_id = 1343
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
        sql = f"SELECT SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion FROM {category_table} WITH (NOLOCK) WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL AND SubCategoryName NOT LIKE '%all%' ORDER BY SubCategoryID"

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

        product_count=""

        reps_data=response.xpath('.//div[@class="row products_category"]//div[starts-with(@class, "product-layout product")]')
        # print(reps_data)
        for url_data in reps_data:
            product_url=url_data.xpath('.//a/@href').get()
            print(product_url)
            
            yield scrapy.Request(url=product_url, headers=self.headers, callback=self.product_parse, meta={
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
        
        next_page= response.xpath('.//link[@rel="next"]/@href').get()
        print(next_page)
        if next_page:
            next_page_url=next_page
            yield response.follow(url=next_page_url, headers=self.headers,callback=self.parse, meta={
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
        print('PRODUCT_URL:',response.url)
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

        mrp_price=response.xpath('.//span[@id="formated_price"]/text()').get()
        mrp_price = mrp_price.strip().replace('₪', '') if mrp_price else None
        print(mrp_price) 
        images = response.xpath('.//div[@class="item"]//a/@href').getall()
        # images = ['https:' + i if i.startswith('//') else i for i in images]
        multiimage_url = ' | '.join(images)
        print(multiimage_url)

        script_data=response.xpath( """.//script[@type="application/ld+json" and contains(text(), '"@type": "Product"')]/text()""").get()
        # print(script_data)
        data=json.loads(script_data)
        title=data['name']
        print(title)

        product_url=data['url']
        description=data['description']
        try:
            brand=data['brand']['name']
        except:
            brand=''
        print(brand)
        product_id=data['sku']
        print(product_id)
        img_url=data['image']
        print(img_url)
        price=data['offers']['price']
        stock=data['offers']['availability'].split('/')[-1]
        if stock == "InStock":
            is_available = 1
        else:
            is_available = 2 
        print(is_available)
        
        # image="|".join(data['image']['contentUrl'])
        # print(image)
        # if "aggregateRating" in data:
        try:
            rating=data['aggregateRating']['ratingValue']
        except:
            rating=''
        try:
            no_of_rating=data['aggregateRating']['reviewCount'] 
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



