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


class LoiuyProductsSpider(scrapy.Spider):
    name = "loiuy_products"
    allowed_domains = ["loi.com.uy"]
    start_urls = ["https://loi.com.uy/index.php?ctrl=productos&act=obtenerProductosLoadStone&categoryId=298&metodo=categoryRecommendations-popularByCategoryPath&rcuid=699599111"]

    headers={'accept':' */*',
    'accept-language':' en-US,en;q=0.9',
    'cookie':'PHPSESSID=bpbvpp78vcrvrhekv0batjcvtu; visita_id=699599111; _gcl_au=1.1.1647811313.1794922337; _ga=GA1.1.583403314.1794922337; _fbp=fb.2.1794922337359.350504305383062408; _tt_enable_cookie=1; _ttp=01M7MVAN3GEC8BXXJ706R7TKCW_.tt.2.1794922337392; ttcsid=1794922337395::18mE1zzQwtxhTVYHTiAc.1.1794922347412.0::1.-2998.0::0.0.0.0::0.0.0; ttcsid_CG4CCBBC77UDBVQ97KGG=1794922337394::QWLWa2OKT90U2dfR8BPE.1.1794922347414.1; _ga_FF06M7YPGZ=GS2.1.s1794922337$o1$g1$t1794922363$j34$l0$h0$dU-5neo6h1oogoAGo7SdhdqcVASG-EIyNew; cookie_consent=denied; cf_clearance=Cr-Y0WhFZwvWMsTusHCwmImWrpqGW4x2Z6GQG_hYOdwMCqYdEnQTTHSgYAU6bfNTM53gRWc3uCu9GO-IYAreeQmIneZ3NAtN-_nPVFssnLzZ0dUsmHXiL73bK_c3w1mv40liqFwQ5jogYB9TmihiR-Pep_wKqLppdx06BtE529FZ5Dv7LBxS13fT7b3486DrdqkomVLZs-FZB2dUURDvpMnPQI619iHi-IBU61mJqr0HZXuv3tFIoFuG0I5tb_1MiA29cGmKRG2x3T_5AFYo7uKPhMGZi8H7YoWmopvvpwF50TASZgBJtg061RN6EPnfKmAvzgvE6Dah3L5TU2E4eYd_h2SnrkF46nU0fdscB90WW2yGV8Jm5qlr4aVF3Q; last_url=%2Fproductos-belleza%2Fcuidado-cabello; g_state={"i_l":0,"i_ll":1795522994556,"i_b":"vy6hIQFV+w/37qRz5zksGoRmURKZYLJfPXhF0jabUNg","i_e":{"enable_itp_optimization":24},"i_et":1795522994556}',
    'priority':' u=1, i',
    'referer':' https//loi.com.uy/productos-belleza/cuidado-cabello',
    'sec-ch-ua':' "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
    'sec-ch-ua-mobile':' ?0',
    'sec-ch-ua-platform':' "Windows"',
    'sec-fetch-dest':' empty',
    'sec-fetch-mode':' cors',
    'sec-fetch-site':' same-origin',
    'user-agent':' Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36'}
    
    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,
        "FEED_EXPORT_ENCODING": "utf-8",
        # Better: load this from an environment variable instead of hardcoding it
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    domain="https://loi.com.uy/"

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
        site_id = 1205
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


        json_data=json.loads(response.text)
        for data in  json_data:
            product_id=data['id']
            print(product_id)
            title1=data['titulo']
            title2=data['subtitulo']
            if title1 and title2:
                title=title1+" "+str(title2)
            else:
                title=title1
            print(title)
            description=data['descripcion']
            print(description)
            product_url=self.domain+data['urlseo']
            print(product_url)
            img_url=data['foto']
            price=data['precio'][0]
            print(price)
            mrp_price=data['precio_mercado']
            print(mrp_price)
            stock = data["stock"]
            is_available = 1 if stock != 0 else 2
            print(is_available)
            try:
                rating=data['calificaciones']['promedio']
                no_of_rating=data['calificaciones']['cantidad']
            except:
                rating=''
                no_of_rating=''
            print(rating)
            print(no_of_rating)
            nombre=data['fabricante']['nombre']
            nombre_marca=data['fabricante']['nombre_marca']
            brand=nombre +" "+str(nombre_marca)
            print(brand)


            ProductCodeName = ""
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
            # item['multiimage_url']=image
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








