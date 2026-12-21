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

class GngcaProductsSpider(scrapy.Spider):
    name = "gngca_products"
    allowed_domains = ["www.gianttiger.com"]
    start_urls = ["https://www.gianttiger.com/collections/shampoo-and-conditioner?no_scroll=&store_inventory=bopis&online_inventory=sth&p=1"]


    headers = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language': 'en-US,en;q=0.9',
    'if-none-match': '"sfr:computation:v2:7d60989724cd50e082d1425c5cd63b57fcda632d61adac02691fadcea55ac90b:62b1a0a3e6f38515e1ba729bee211379"',
    'priority': 'u=0, i',
    'sec-ch-ua': '"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-ch-viewport-width': '859',
    'sec-fetch-dest': 'document',
    'sec-fetch-mode': 'navigate',
    'sec-fetch-site': 'none',
    'sec-fetch-user': '?1',
    'upgrade-insecure-requests': '1',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36',
    'cookie': 'localization=CA; _shopify_essential=:AaEPq03OAAEA_buJvmlJuPtL5k6Ax3XWHfuVOpY35DnW0n3DnnME8GtyEvQNHPZdy9i7RNyd-PUvRMZa_K6Z0fWLmIE:; _ga=GA1.1.261155639.1791264248; __kla_id=eyJjaWQiOiJObU01TnpJMk5UY3RNR0k1T1MwME9ERTBMV0UwTmpRdE4ySTFPRE15WWpNeE9XTTMifQ==; __rmid=653b7b29-217c-4289-8fdc-ff4152cdf180; ajs_anonymous_id=64da4a2e-3ea2-4e3b-8d31-b016914cfcbe; _gcl_au=1.1.203175245.1791264252; _fbp=fb.1.1791264252924.913124795459178266; usprivacy=1---; notice_preferences=0:; notice_gdpr_prefs=0:; cmapi_gtm_bl=ga-ms-ua-ta-asp-bzi-sp-awct-cts-csm-img-flc-fls-mpm-mpr-m6d-tc-tdc; cmapi_cookie_privacy=permit 1 required; cart_currency=CAD; _shopify_cmp=3amps._INMH_f_f_JeFnE2tAT6uiOmvJnh1TmA_%7B%7D%23e274afe5-0695-4ece-b993-063514ab4e8b-1795507001; TAsessionID=aac60052-1a41-4431-b54a-70101b82a235|EXISTING; notice_behavior=implied,us; _ga_58GXXZL2ND=GS2.1.s1795507003$o8$g0$t1795507003$j60$l0$h112013213; _uetsid=97ce4dd0e7dc11f18f891309ebff5f45; _uetvid=29afcd50c14611f188095db17853f251; cto_session=%7B%22sessionId%22%3A%22553d547f-e586-4261-8fc0-d375ec0c4856%22%2C%22expiresAtMs%22%3A1795508805361%7D; cto_bundle=0HDN319Pb2J3ZGhtWVRCNmdGWVlqN2szcVg0UGZnNW05RkpkdnhaWjB6aHRIempheTJ2NjNIdXJ2JTJGclMwUDdRemxKaXZtSllOTDA2N0YlMkJ5Q3JHamo1aDlLdzRLN0JVM0QwWTJOT3NacDlPcDlSeThiZW81ZlRtZnZBdzZkN2I1YzdiZzBLT1F0MElFOGdqRDdEbG1CWGxjajZBJTNEJTNE; _dd_s=aid=1128f3f6-1295-402e-b5f0-563b0080f7b7&logs=1&id=3f6f522b-9964-42aa-809a-bc21e2924e70&created=1795507004005&expire=1795507907462',
        }
    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

    # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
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
        site_id = 996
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

        resp_data=response.xpath('.//script[contains(text(), "window.ShopifyAnalytics.meta.currency")]/text()').get().split('  var meta = ')[-1].split('for (var attr in meta)')[0].replace('}};',"}}").strip()
        json_data=json.loads(resp_data)
        # print(json_data)
        prd_data=json_data['products']
        for urls in prd_data:
            product_url='https://www.gianttiger.com/products/'+urls['handle']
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
        
        next_page=response.xpath('.//link[@rel="next"]/@href').get()
        if next_page is not None:
            next_page_url='https://www.gianttiger.com'+str(next_page)
            print(next_page_url)
            yield response.follow(url=next_page_url,headers=self.headers, callback=self.parse,meta={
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
        print('product_url',response.url)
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

        description=response.xpath('.//meta[@name="description"]/@content').get()
        print(description)
        img_url='https:'+response.xpath('.//div[@class="product-gallery__image-wrapper swiper-slide"]//img/@src').get()
        print(img_url)

        resp1_data=response.xpath('.//script[contains(text(), "window.ShopifyAnalytics.meta.currency")]/text()').get().split('  var meta = ')[-1].split('for (var attr in meta)')[0].replace('}};',"}}").strip()
        json_data1=json.loads(resp1_data)
        # print(json_data1)
        brand=json_data1['product']['vendor']
        variants=json_data1['product']['variants']
        for var_data in variants:
            product_id=var_data['sku']
            title=var_data['name']
            price=var_data['price']/100
            var_id=var_data['id']
            product_url=response.url+"?variant="+str(var_id)
            print(product_url)

            
            item = ProductItem()

            item["title"] = title
            item["price"] = price
            item["link"] = product_url
            item["img"] = img_url
            item["sku"] = product_id
            item['brand']= brand
            # item['rating']= ''
            # item['product_rating'] = ''
            # item['product_total_ratings'] = ''
            item['description']= description
            # item['ingredients']=ingredients
            # item['multiimage_url']=img_url_list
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