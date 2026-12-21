import scrapy
from ..items import ProductItem
import chompjs

import sys
import pyodbc
import re

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class FrmsnProductsSpider(scrapy.Spider):
    name = "frmsn_products"
    allowed_domains = ["www.farmaciasannicolas.com"]
    start_urls = ["https://www.farmaciasannicolas.com/category/cuidado-facial/02103"]

    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language':'en-US,en;q=0.9',
    'cookie':'.AspNetCore.Antiforgery.fXYun8Pxkzs=CfDJ8FxhxUqTIG9KqOkiu9dQlLYhLUeJop304fHunJABeq2U-ZqJ7RNDFEl3aIxYYf3ui2pZPfsJWLvpqqwE99lQE4blyJfP0dDyOGQDohnVVVGpV0t1GKa_7jCytR5D4gGumFP1S9AHA0lVTUk4H-53cNU; _gcl_au=1.1.575578961.1796982415; _fbp=fb.1.1796982415415.85564821850470577; _ga_0TC7X4MX9S=deleted; _gid=GA1.2.360322117.1797242100; _gat_UA-167455315-2=1; _ga_QQGHWESCGQ=GS2.1.s1797255845$o7$g1$t1797256063$j27$l0$h0; _ga_53D4TE8KSC=GS2.1.s1797255845$o7$g1$t1797256063$j27$l0$h1677577858; _ga_0TC7X4MX9S=GS2.1.s1797255845$o4$g1$t1797256063$j27$l0$h0; _ga=GA1.2.824601043.1796982415; OrderId=b7080592-7b9b-4cf2-8ae3-24be144cdc77',
    'priority':'u=0, i',
    'sec-ch-ua':'"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
    'sec-ch-ua-mobile':'?0',
    'sec-ch-ua-platform':'"Windows"',
    'sec-fetch-dest':'document',
    'sec-fetch-mode':'navigate',
    'sec-fetch-site':'none',
    'sec-fetch-user':'?1',
    'upgrade-insecure-requests':'1',
    'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'}

    domain="https://www.farmaciasannicolas.com"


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
        site_id = 1302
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
            cat_url=category_url+str('?page=1')
            yield scrapy.Request(
                url=cat_url,
                callback=self.parse,
                headers=self.headers,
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
        print(response.url)
        reps_data=response.xpath('.//div[@class="product-item"]')
        for url_data in reps_data:
            product_url=self.domain+url_data.xpath('.//a/@href').get()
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
        # print('-------------------------------------------------')
        

        next_page= response.xpath('.//a[@class="btw-page-link next-active"]/text()').get()
        # print(next_page)
        if next_page:
            next_page_url=response.url.split('page=')[0]+"page="+str(next_page)
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse, meta={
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
        product_id=response.url.split('/')[-1]
        prd_text=response.xpath('.//div[@class="prodd-content"]')
        img_url=prd_text.xpath('.//picture/img/@src').get()
        if img_url and not img_url.startswith('http'):
            img_url = 'https://www.farmaciasannicolas.com/' + img_url
            
        title=prd_text.xpath('.//div[@class="inner-col"]//h1/text()').get()
        try:
            mrp_price = prd_text.xpath('//div[@class="pri-before mb-2"]/strong/text()').get().replace('$','')
        except:
            mrp_price=""
        print(mrp_price)
        price = prd_text.xpath('//div[contains(@class,"price-box-item")]/strong[@class="price"]/text()').get().replace('$','')
        print(price)
        texts = response.xpath('//div[contains(@class,"prodd-info-accordions")]//text()').getall()
        description = " ".join(t.strip() for t in texts if t.strip())
        if description == "":
            description= title+" with "+str(product_id)
        print(description)
        brand = response.xpath('normalize-space(//div[@class="meta"][contains(., "Laboratorio:")]/a/text())').get()
        if brand is None:
            brand = response.xpath('normalize-space(//div[@class="meta"][contains(., "Marca:")]/a/text())').get()
        print(brand)
        print('----------------------------------')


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
        # item["is_available"] = is_available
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




