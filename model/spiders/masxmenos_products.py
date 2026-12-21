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

class MasxmenosProductsSpider(scrapy.Spider):
    name = "masxmenos_products"
    allowed_domains = ["www.masxmenos.cr"]
    start_urls = ["https://www.masxmenos.cr/higiene-y-belleza"]

    headers = {
            'accept': '*/*',
            'accept-language': 'en-US,en;q=0.9',
            'content-type': 'application/json',
            'origin': 'https://www.masxmenos.cr',
            'priority': 'u=1, i',
            'referer': 'https://www.masxmenos.cr/higiene-y-belleza?page=6',
            'sec-ch-ua': '"Not:A-Brand";v="8", "Chromium";v="156", "Google Chrome";v="156"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-origin',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36',
            'cookie': '_fbp=fb.1.1793598719361.811746283567869047.AQYCAQMC; VtexRCMacIdv7=2398fc2b-9112-43bf-b7a5-ea5d01d7ef06; vtex-search-anonymous=d3d0f8298a9847258bbbcfbcb26cf356; checkout.vtex.com=__ofid=c84507b12d574b9980c5198e80ed8182; _tt_enable_cookie=1; _ttp=01M6DD1G6DKRYZWG9KGDTYZ1QJ_.tt.1.1793598734542; _ga=GA1.1.37014182.1793598736; VtexWorkspace=master%3A-; CheckoutLocale=es-CR; vtex_session=eyJhbGciOiJFUzI1NiIsImtpZCI6IjNiMmY4YTdjLTMwYjYtNDEwNi1hNzlhLTBiMTQ0MzY0N2MxMSIsInR5cCI6IkpXVCJ9.eyJhY2NvdW50LmlkIjpbXSwiaWQiOiIxODU3NjgzYS1iMTBhLTRlMzAtYjRmNS1jYWJjMzU0Zjk5YjMiLCJ2ZXJzaW9uIjozLCJzdWIiOiJzZXNzaW9uIiwiYWNjb3VudCI6InN1cGVybXhtY3IiLCJleHAiOjE3OTQzODE5MTYsImlhdCI6MTc5Mzk0OTkxNiwianRpIjoiNmRjZTA3ZmUtNjVlNy00YTI5LWI2ZjctYmYxZmY0ODFlNmI1IiwiaXNzIjoic2Vzc2lvbi9kYXRhLXNpZ25lciJ9.ChhAa2TgVyixZhVujP1LEyjoo0oPAIjzqX432Y-w3yAS-xazlGRZMPo1Yh7qEQOV391u80wfuwQDG82W8ICP7Q; vtex_segment=eyJjYW1wYWlnbnMiOm51bGwsImNoYW5uZWwiOiIyIiwicHJpY2VUYWJsZXMiOm51bGwsInJlZ2lvbklkIjoiVTFjamQyRnNiV0Z5ZEdOeWMzQXpNRE14IiwidXRtX2NhbXBhaWduIjpudWxsLCJ1dG1fc291cmNlIjpudWxsLCJ1dG1pX2NhbXBhaWduIjpudWxsLCJjdXJyZW5jeUNvZGUiOiJDUkMiLCJjdXJyZW5jeVN5bWJvbCI6IuKCoSIsImNvdW50cnlDb2RlIjoiQ1JJIiwiY3VsdHVyZUluZm8iOiJlcy1DUiIsImNoYW5uZWxQcml2YWN5IjoicHVibGljIiwiZmFjZXRzIjoiYWNjZXNzY29udHJvbGxpc3Q9d2FsbWFydGNyc3AzMDMxOyJ9; vtex_binding_address=supermxmcr.myvtex.com/; vtex-search-session=101c68f32a8c44a59833cde2a560967e; biggy-search-history=4014585%2C000000000070594669-UN%2C5152; VtexRCSessionIdv7=aca7b2a7-b66e-430d-a45c-e60870ca413b; __gads=ID=f54ccd0f9d88cc32:T=1793598720:RT=1793970494:S=ALNI_MaOkRJbEGYGQrX-9ghxb_4U3qvb7w; __gpi=UID=000015cb45e0f14c:T=1793598720:RT=1793970494:S=ALNI_MYb5vg-lzBTD7pheG09WAWR4ewCPg; __eoi=ID=e0c9183c11482e85:T=1793598720:RT=1793970494:S=AA-AfjaCvEqlJDWIj0ks2WbG4Ht4; CheckoutOrderFormOwnership=nvD0wWS3JSy9LJHncEf7H3U87JuWyWnsz0ioH1MH6pYgIvjTY61H76e9xulkKef%2B; _gcl_au=1.1.1779420999.1793598736.-.-.1793598736.1619750.1793949684.1793970623; _ga_JMGXZJPPCB=GS2.1.s1793970490$o4$g1$t1793970690$j56$l0$h0; ttcsid_CSN2RHBC77U7NCGBRHDG=1793970493638::JMmk0n3u5XN0EUceJgqg.4.1793970691271.1; ttcsid=1793970466480::PoVTo3-QqnZCsUD7x9Uc.4.1793970691271.0::1.224494.154713::2320576.45.195.187::224295.438.5505',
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
        site_id = 1129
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
            category_url=category_url+"?page=1"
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
        # VTEX stores the state in <template data-varname="__STATE__"><script>{...}</script></template>
        raw = response.xpath('//template[@data-varname="__STATE__"]/script/text()').get()

        # fallback if your page uses a plain script tag:
        # raw = response.xpath('//script[contains(text(),"Product:sp-")]/text()').get()

        state = json.loads(raw)

        def ref(x):
            """Resolve {"type":"id","id":"..."} pointers into the flat state dict."""
            if isinstance(x, dict) and "id" in x:
                return state.get(x["id"], {})
            return x

        for key, p in state.items():
            if not key.startswith("Product:") or "productId" not in p:
                continue

            sku = ref(p['items({"filter":"ALL"})'][0])
            seller = ref(sku["sellers"][0])
            offer = ref(seller["commertialOffer"])

            product_id = p["productId"]
            description = p.get("description")
            title = p["productName"]
            product_url = response.urljoin(p["link"])
            price = offer.get("Price")
            mrp_price = offer.get("ListPrice")
            imageUrl = [ref(i)["imageUrl"] for i in sku["images"]]
            img_url=imageUrl[0]
            multi_img = "|".join(ref(i)["imageUrl"] for i in sku["images"])

            rating = None    
            no_of_rating = None 
            stock = offer.get("AvailableQuantity")
            if stock != 0:
                is_available = 1
            else:
                is_available = 2 
            brand = p.get("brand")
            ean = sku.get("ean")

            # print(product_id)
            # print(description)
            # print(title)
            # print(product_url)
            # print(price)
            # print(mrp_price)
            # print(img_url)
            # print(multi_img)
            # print(rating)
            # print(no_of_rating)
            # print(stock)
            # print(brand)
            # print(ean)
        # print('---------------------------------------------------------------------')


            ProductCodeName = "EAN"
            ProductCodevalue = ean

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
            item['rating']= ''
            item['product_rating'] = ''
            item['product_total_ratings'] = ''
            item['description']= description
            item['ingredients']=''
            item['multiimage_url']=multi_img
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
    
        next_page=response.xpath('.//link[@rel="next"]/@href').get()
        print(next_page)
        if next_page:
            
            yield response.follow(url=next_page, headers=self.headers,  callback=self.parse, meta={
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
                dont_filter=True,)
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
            