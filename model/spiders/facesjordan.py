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

class FacesjordanSpider(scrapy.Spider):
    name = "facesjordan"
    allowed_domains = ["www.facesjordan.com"]
    start_urls = ["https://www.facesjordan.com/collections/face-wash"]

    domain="https://www.facesjordan.com"

    custom_settings = {
        "DOWNLOAD_DELAY": 0.1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

        # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language':'en-US,en;q=0.9',
    'cookie':'_shopify_essential=:AaFdp3WbAAEA3frcnvJ7odozlkXsEh200aP_ontO4z_qiiUU_IZzm08zLQv0gyYKnpbRrwyz-BnUwoN9GRJR769UPvI:; _shopify_analytics=:AaFdp3XjAAEAy2nKftcM53n5ewfTu9Me6h0Z2Vv7b0-TZ1-1O1ZA_PDJnu2FkVOa0g-GgVXYVaqPBDYPiNDp5nQVjso:; _shopify_marketing=:AaFdp3XjAAEAfJv4_kCYiteF6kFFxEQJx9ywCJoQCXmQo8cOLeYZUFrxYW0eSd5g0mDoYCANfY1ZL9Ax1F3ZZTLp9Tw:; localization=JO; _shopify_cmp=3.AMPS_INMH_f_f_2RKsM19VR3af6AolG09YLg_%7B%7D%2302f75cc9-4c62-4214-98ac-7d8a41cf75c6-1796025170; _ga=GA1.1.1502084732.1796025172; _ga_LWE2VZ4P43=GS2.1.s1796025172$o1$g0$t1796025172$j60$l0$h0; _fbp=fb.1.1796025173607.203092247511645622',
    'priority':'u=0, i',
    'sec-ch-ua':'"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
    'sec-ch-ua-mobile':'?0',
    'sec-ch-ua-platform':'"Windows"',
    'sec-ch-viewport-width':'731',
    'sec-fetch-dest':'document',
    'sec-fetch-mode':'navigate',
    'sec-fetch-site':'none',
    'sec-fetch-user':'?1',
    'upgrade-insecure-requests':'1',
    'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'}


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
        site_id = 1061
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

        product_count=''
        resp_data=response.xpath('.//li[starts-with(@class, "grid__item item-row  wide--one-quarter post-large--one-third large--one-third medium--one-ha")]')
        for url_data in resp_data:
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


        description = response.xpath('.//meta[@name="description"]/@content').get(default="")
        description = html.unescape(description)   # fixes &amp;

        # optional: fix mojibake like â€™ if the site itself serves it broken
        try:
            description = description.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

        variants_info = response.xpath('.//script[contains(text(),"window.ShopifyAnalytics = window.ShopifyAnalytics")]/text()').re_first( 'var meta =(.*)')
            # extract_first()r
        # print(variants_info)
        variants_json = chompjs.parse_js_object(variants_info, unicode_escape=True)
        # print(variants_json)
        brand=variants_json['product']['vendor']
        product_id=variants_json['product']['variants'][0]['id']
        print(product_id)
        title=variants_json['product']['variants'][0]['name']
        price=variants_json['product']['variants'][0]['price']/100
        product_url=response.url
        img_url='https:'+response.xpath('.//img[@id="product-featured-image"]/@src').get()
        # print(img_url)

        img_data=response.xpath('.//ul[@id="ProductThumbs"]//li')
        # print(img_data)
        image_list = []
        for img in img_data:
            multi_img='https:'+img.xpath('.//img/@src').get()
            print(multi_img)
            image_list.append(multi_img)
        
        separated_images = "|".join(image_list)
        print(separated_images)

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
        item['multiimage_url']=separated_images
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
