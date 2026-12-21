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


class AquaelzooplProductSpider(scrapy.Spider):
    name = "aquaelzoopl_product"
    allowed_domains = ["www.aquaelzoo.pl"]
    start_urls = ["https://www.aquaelzoo.pl/2-psy"]

    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language':'en-US,en;q=0.9,en-IN;q=0.8',
    'cache-control':'max-age=0',
    'cookie':'PHPSESSID=b4n7seceejso3r4jnq1ojqsuci; _smsps=; _cs_c=0; fp_ccid=26723e6b7d72ab44b4ff436eb3b4009eea1430ee; fp_sid=36969c4ae691d44adc8f61538ea4045a94bb92fd; _fbp=fb.1.1790764956686.202371449502153271; CookieConsent={stamp:%27fOCGVlcjE6ZIWkoVHJimK32ghZc3xw3odOha2r0qGdABpg/SZ22tzg==%27%2Cnecessary:true%2Cpreferences:true%2Cstatistics:true%2Cmarketing:true%2Cmethod:%27explicit%27%2Cver:1%2Cutc:1790764966999%2Cregion:%27in%27}; _gcl_au=1.1.1457807208.1790764967; _ga=GA1.1.262434555.1790764955; 47370_fts=1790765242256; PrestaShop-cc72c238c5ae8a4c464ff034f590a00d=def502006ab41069bb89a12a7ceb7d507a94073de861c0a24cb2ffac46bef3cb46d9926c7e94ff933437caec7e47f285e61b69a34ae63757a2ff3ddc93401518af6402dc4d00c1422126c5eb677ef95aec0dbc4aa5966de2bec7d0f07b5db1cda3b04dcffa6d4c9a4456c15256e53fb4ad3d316789eeaa2e0105ce8517a7e10c9365c4af2219da1ef818585a86c1667bdec559c7b8d3ef150282edb45515afe8207e58d518889021a46289b7320699c0c85a617d0939820b8e11fef22620257562bec9ad0542315c298ade92493509ddd57c5970fb341da70b4974e6acab323613b0baca5c901077d483d31906cbda517585681443bb809c896181ffefe086818189bb64d32bb279d6d64c8b64664ef06092540863e5c08ed10bf0821cb5329b1cdf4d87c2c95132c5c0ea6bf0c0bf4f531f00f374f6aceb6f83bf9fc5f6c30deb1c9ef20c6f22e72fce845ab8f4e46cdf3302e744ce5450b4f2aee4e367e8be984ee83d76a60562e50a0c90f8247d2213d77d5046fa051f4582310d15cad01e830d005ee3fedc1f17b2c322acba71e54f816317a112; popup_v2_116550=true; _ga_311DKBDZ3D=GS2.1.s1790829517$o3$g1$t1790832657$j58$l0$h0; _uetsid=ad3bb960bcbb11f192a8d9344270cad4; _uetvid=ad3bce70bcbb11f1b2f9a975c5494f1d; _cs_id=46079689-1ced-a531-e6b4-cd39156a9ca9.1790764955.4.1790834930.1790834930.1.1824928955531.1.x; _cs_s=1.0.U.9.1790836730080',
    'priority':'u=0, i',
    'referer':'https://www.aquaelzoo.pl',
    'sec-ch-ua':'"Chromium";v="154", "Microsoft Edge";v="154", "Not A(Brand";v="99"',
    'sec-ch-ua-mobile':'?0',
    'sec-ch-ua-platform':'"Windows"',
    'sec-fetch-dest':'document',
    'sec-fetch-mode':'navigate',
    'sec-fetch-site':'same-origin',
    'sec-fetch-user':'?1',
    'upgrade-insecure-requests':'1',
    'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0'}
    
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
        site_id = 984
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
        product_count=""
        resps_data=response.xpath('.//div[@class="product-miniature-information"]')
        for prd_data in resps_data:
            product_url=prd_data.xpath('.//a/@href').get()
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
            
        next_page=response.xpath('.//a[@rel="next"]/@href').get()
        if next_page is not None:
            next_page_url=next_page
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse, meta={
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
            
    
    def product_parse(self, response):
        print('product_url', response.url)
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


        div_data=response.xpath('.//div[contains(@id, "product-details")]/@data-product').get()
        json_data=json.loads(div_data)
        # print(json_data)
        print('=================================================================================')
        product_url=response.url
        title=json_data['name']
        description=json_data['description']
        producut_id=json_data['id']
        company_name=json_data['manufacturer_name']
        price=json_data['price_amount']#.replace(',','.').replace('xa0zł','')
        stock_info=json_data['availability']
        if stock_info == "available":
            stock="in stock"
        else:
            stock="out of stock"
        img_url=json_data['cover']['large']['url']
        print(img_url)
        print('--------------------------------------')
        url_list=json_data['images']
        multi_img_url=[]
        for images in url_list:
            # print(images)
            
            urls=images['large']['url']
            # print(urls)
            multi_img_url.append(urls )
        img_url_list='|'.join(multi_img_url)
        print(img_url_list)
        product_id=response.url.split('-')[-1].split('.')[0]
        print(product_id)

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item['brand']= company_name
        # item['rating']= ''
        # item['product_rating'] = ''
        # item['product_total_ratings'] = ''
        item['description']= description
        # item['ingredients']=ingredients
        item['multiimage_url']=img_url_list
        # item['qty']= size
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
        