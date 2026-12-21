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

class CfkeProductsSpider(scrapy.Spider):
    name = "cfke_products"
    allowed_domains = ["www.carrefour.ke"]
    start_urls = ["https://www.carrefour.ke"]
    domain="https://www.carrefour.ke"

    headers={'accept':'application/json',
        'accept-language':'en-US,en;q=0.9',
        'access-control-allow-credentials':'true',
        'appflavour':'carrefour',
        'appid':'Reactweb',
        'channel':'c4online',
        'content-type':'application/json; charset=utf-8',
        'cookie':'cart_api=v2; AKA_A2=A; maf-session-id=9C679DFB-B6D9-4F1D-83F6-5A325F010B84; selectedTabData={"selectedTabId":"93","productType":"ANY","serviceTypes":"SLOTTED|DEFAULT|MKP_GLOBAL","pagePath":"homepage-standard-ken-2025","pageType":"Homepage","pageId":"4122","pageUid":"Scheduled-new-kenya"}; posInfo=express=KE4_Zone01,food=684_Zone01,nonfood=681_Zone01; tabInfo=SLOTTED|DEFAULT|MKP_GLOBAL#ANY,EXPRESS|QELEC|QMKP#ANY; mafken-preferred-delivery-area=Westlands - Nairobi; device-id=96b1c72c85817d143216a2807dc202fd; _uetsid=91a991c0c18511f19b0be723574a0309; _uetvid=91a9b900c18511f1af3e351f415a8355; _clck=1pfyo1h%5E2%5Ega2%5E0%5E2470; gtoken=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IjI1NmI4NjFjNDc1MzljZWZiNjg5NTY0YTdjYTc2NmVkIn0.eyJpc3MiOiJodHRwczovL2F1dGgtbWFuYWdlci5tYWZyc2VydmljZXMuY29tIiwic3ViIjoiZ3Vlc3R8YjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJhdWQiOiJ1cm46bWFmOnJlc291cmNlOnBsYXRmb3JtIiwidWlkIjoiYjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJqdGkiOiJjMjZlMjExNC1kZjE4LTRmNjMtYWE2OC0wMjljMjg1ODcxOTIiLCJpYXQiOjE3OTEyOTE0ODQsImV4cCI6MTc5MTI5NTA4NH0.GfPc_Ua095h7snUSzU7Bd58gJ5n26mIqYUEXKlp659LYSOmkRVsihdw_J0Zq2wuN7Y2lXCbQlN_gKqnx11Hdt1QEukx83sKcqvJbcwvmh8qfjRQnuvNOK9pq0vu7XnfyEvM7Gs1xPGchBBB21cxp26zrmrBFczW96fu5b81WZhUNHJWGl4YaNgRAvFP-GiW7QxCm6ZXAU-sn0bgmnA9vQwLbpZqNQrzrr-iA4hJhRFrHcS1CawmKaFCdfmpTS9T2QsZavAA2viiN6PcVKmjmWP6AuvoCgCGs1KdCxsAs1hLB0gC_i0wg8BVN5JaT7rPGgfZ4U9BUzhgkjAOy7b5jJQ; guid=b22706f500e7d66dfa73b4a88e6b11ac; JSESSIONID=684D321F2220F43CE2160AA4AF7287F5; _clsk=1qbscv3%5E1791291485943%5E1%5E0%5Et.clarity.ms%2Fcollect; storeInfo=mafken|en|KES; future-express-delivery=false; RT="z=1&dm=www.carrefour.ke&si=74fdefb8-dbd5-4565-bf90-4028d1ae9d87&ss=muwop65w&sl=1&tt=1kj&rl=1"; _abck=2B9390DA2E7A615DE0794A02AF5C6699~0~YAAQTJUjFyoxofOgAQAAnbtPERAg5+TmrREE60nyFbg+eRN3vjFJO5V6bQX7RRNgJXdPfviuYXFOVR2kKzOvCGMALpNVf1shQNyawn3UL5BYoj0VL/E7v/PmtoyUisdFapMfprD+weSPckPWVVZzf5/ZDDsp+NjNO/kqNmbM7MCMPIJLMot5D1Q9YvhcyBbbYQdssfaCxxX25Xo7ydw7SR72MOnIfXfCqp9WcmbvzgQSZn67TNsY8t2CkcorVPgY5gRiz7eKlL8unnjwK1v9hecs4bXlm0RpYUUaK/ahChbjkGPhDicncG4h/4VrSmXdUfxQfEHPByJbcRaSeo7bZO7U9gLrmePzjo6r3KXa/5FFYcAOubxltDezX+5jnYrzxR4DLAu97cMIl8Y+MeojXTc6kcxrEaqDNdTJ5jh4rtNqKFBUkDkSFZDL/vMKcVZhN0nT7T5BEfcriRce9MIaruAlWO1uEFYYfELHYC9RwySX8WyNkFVq6/j283dSMRLtLy7XI5mvN9jprdxzWqJHytY1fWzUC1fTWHppY7WXLFIobjTd4nx1yj92HCHZnlgcVU8dXwOE/TfwMjwhfFNyPAYpsUsvxKIFdPYLQW4VhquVichsi6I/YxLW/hdK+TrPN7mq8/QUL3hiAs/cz9KEOmP4IlSiw4gJUEw4N/XnlYK5oq/9rjI5Roo=~-1~-1~-1~AAQAAAAG%2f%2f%2f%2f%2f6qM2A6Cpy2+Q4xLbCgGmwPvsipWU3BvhOLgc0AJ8iTlFJ6XkhoV%2fWvzuF0x9eO7S4NCR88bHJzM7HEHEMtRjXGA3XpTpeYdit4x%2f98VsORBRJNDO4g2eKhwhWGUC9ADHTojQYk%3d~-1; bm_sz=A9E72E1E90F11167D170E08194DAE3B5~YAAQTJUjFysxofOgAQAAnbtPEQH+IMlrCJjb9vyDODckxuHreSiMuvc6vHdhkgGUKCm/puX1E3jsb+yr2OQEQ+hyDben0pqaPb02p2JAE4llgbDoiWOKu+PObsEZQAH35TUzG8kvSTvwtWybnY6H20aoq3A7YQc3GK0YK/6QjVdGm/IrqvGWyrYuGSeivYCNpA7AjakPxppBGxM/ShrE6+pD8LMnahz/TIYPQiLxTs01J6yXH7BjiZpCvvEIIeie/s0vqmsZa4rzcYGU7dNtFE5TT4AFDfVlpyZZHYVMzHczikM1VWtWU+5a9kn1aKhFRC7K6RSiVfpQNUEEI4QeSyuBPLNXHgGAQkfOohfwUcSUV43Ac0ybF7PqT1kLQX96EgkMPPsuhUdrXo7dvXlujAFelTy/r+e4M6TXclACVMgWV/M=~4473411~3224629; ak_bmsc=30B1F6EB5D9C5831D5D86F875528BF2D~000000000000000000000000000000~YAAQTJUjFzgxofOgAQAA+7tPEQFOaGqyUnqQhhAflB+dUYO+6suE5qOKEUp4XsSK2qaCxHtrERYGjEjD8U3sKmTU2Kv37nYEUhLD+BdqaGqjq+/2IC0KKpB7xg0Z/j+AByL2rHuhddLxM3Hqq1hAbORIooXSlcIk2aLbNHPVILogToUec93e1ZhPr82ojafzkut88IiSthvNzHoAoUCfZqvKNKvYaLwg/A6TegieRDkibLu1sZqEDyJOS0fNoYGuEv9WXNj5PgAQeOkqkruuzxvyoh7GgM/lW1NkJVT8PZNIe6H1nLEJr4wDzlK1kz8JAS3Bu5ALCjtbCwVlPQMvTmz0CgysM4f0YYt2KvldsYcl9PFyxA7spebQWSDqC3yvNkDWzg1XNnxDJxq1pMobtEve/qw9ruv81PKSPznxb/5HDo/V9sOlkNGI6N+D+76Qf7vy7ltRW/Z8N8p2iIQ1lEp0yXr4CVzBUZZEJ+yKmB5M5MMWhT8=; bm_mi=6BE5BC066032FDC11166F6E093D04318~YAAQTJUjFzkxofOgAQAA+7tPEQFtYRZa6XTQvwSL5OLWagBlS8g6aq+czV8QZoVMvoG9brK4dqca6C5IT/SFDHfph9Zk35V/WJGOvkxG/EUJ5e3pCLCZhci7KDJiG5DKaZOC9qCkYHCZAk5FI8znBlnMZzEX594GGJHJPCSrOjq9xbIGs3h1HrdVLWTufUSReTY4BNQLa20l0Kus237YMQ1mo9/5EU6qPdNuq0zQptad5XiX7IzSB98jJlZ00zrEQNUTwK+hgjqN8biAA6JkoIemCREsv4dWFZZzmsx635AObwBPNQiY/myyh5J2SXCqwVZqLSYArZDMpgfD~1; bm_sv=346FAD54F5E88DC6F027C27FF67B047F~YAAQTJUjFzoxofOgAQAA+7tPEQEZM/+OTdCB1dRvJBXIbKR1G/2sn9FkMCB1qiBlPQWX9lh48u7FaQNrBgyvslKBUJHsYqKM0dJZUli4zBy5R/5yjq8f1vUYNeikSEeD9fFNU0mFymsX3M+wIXWZs/6SHPAVfbmZlnDdDMcTlivbay6WF6RQ6g6FYRu4I6uK5E+ngI/jrWg2HfPpEpPJ57XsL1vBRJR5BBSEpGCMi0RiSJ/jvgSNexorKp7Q2MXlJd1GCLM6uQ==~1',
        'currency':'KES',
        'env':'prod',
        'hashedemail':'anonymous',
        'lang':'en',
        'langcode':'en',
        'latitude':'-1.2672236834605626',
        'longitude':'36.810586556760555',
        'mw_sellerflex_enabled':'false',
        'newrelic':'eyJ2IjpbMCwxXSwiZCI6eyJ0eSI6IkJyb3dzZXIiLCJhYyI6IjMzNTU3MjAiLCJhcCI6IjExMzQ1NDE1MTEiLCJpZCI6ImM0NDJlM2FkODJlMDQyZjUiLCJ0ciI6Ijk5ZTBlNmE2YzllYzQ2OTJmYmI4ZTFlNjQzYzNjMDgxIiwidGkiOjE3OTEyOTE4MDA4MjR9fQ==',
        'posinfo':'express=KE4_Zone01,food=684_Zone01,nonfood=681_Zone01',
        'priority':'u=1, i',
        'producttype':'ANY',
        'referer':'https://www.carrefour.ke/mafken/en',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'servicetypes':'SLOTTED|DEFAULT|MKP_GLOBAL',
        'storeid':'mafken',
        'traceparent':'00-99e0e6a6c9ec4692fbb8e1e643c3c081-c442e3ad82e042f5-01',
        'tracestate':'3355720@nr=0-1-3355720-1134541511-c442e3ad82e042f5----1791291800824',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36',
        'userid':'anonymous',
        'x-maf-account':'carrefour',
        'x-maf-env':'prod',
        'x-maf-revamp':'true',
        'x-maf-tenant':'mafretail',
        'x-requested-with':'XMLHttpRequest'}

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
        site_id = 691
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
        reps_data=response.xpath('.//div[@class="flex w-full flex-col pl-xs md:pl-lg"]//a')
        # print(reps_data)
        for prd_url_data in reps_data:
            # print(prd_url_data.extract())
            product_url=self.domain+prd_url_data.xpath('.//@href').get()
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

        next_page=response.xpath('.//div[@class="hidden"]/a[@rel="next"]/@href').get()
        if next_page is not None:
            next_page_url=self.domain+str(next_page)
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

        raw_stream_data = response.xpath('.//script[contains(text(), "dangerouslySetInnerHTML")][3]/text()').get()#.replace('\\','')
        if isinstance(raw_stream_data, bytes):
            clean_string = raw_stream_data.decode('utf-8')
        else:
            clean_string = raw_stream_data
        js_array_string = clean_string.replace('self.__next_f.push(', '').rstrip(')')
        outer_array = chompjs.parse_js_object(js_array_string)
        raw_payload_block = outer_array[1]
        inner_js_content = raw_payload_block.split(':', 1)[1]
        final_data = chompjs.parse_js_object(inner_js_content)
        # print(final_data)
        print('------------------------------------------------------------------------------')
        target_list = final_data[1][3]['children'][3]['children']
        prd_data = target_list[2][3]['additionalAttributes']
        # print(additional_attributes)
        pdpResponse=target_list[2][3]['pdpResponse']
        # print('-----------------aaaaaaaaaaaaaaa----------------------')
        # print(pdpResponse)
        # prd_data=component_props['additionalAttributes']
        # print(prd_data)
        product_id=prd_data['productId']
        print(product_id)
        title=prd_data['productTitle']
        print(title)
        img_url=prd_data['image']
        print(img_url)
        price=prd_data['price']
        print(price)
        stock_data=prd_data['availableQuantity']
        print(stock_data)
        if stock_data == 0:
            stock='in stock'
        else:
            stock='out of stock'
        mrp_price=prd_data['analytics']['unitPrice']
        # brand=prd_data['productType']
        # print(unitprice)
        # print(brand)

        multiple_urls = ""
        description = ""
        ingredients = ""
        size = ""
        brand = ""

        for component in pdpResponse:
            uid = component.get("uid")
            dto = component.get("componentDTO", {})
            
            if uid == "BrandStockDetails":
                brand_details = dto.get("brandStockDetails", {})
                brand = brand_details.get("brandName", "")

            # 1. Fetch multiple_urls and join them into a single string with | separator
            elif uid == "ProductImageGallery":
                media_list = dto.get("media", [])
                url_list = [item["url"] for item in media_list if "url" in item]
                multiple_urls = "|".join(url_list)
                
            # 2. Fetch description
            elif uid == "Highlights":
                description = dto.get("componentDescription", "")
                
            # 3. Fetch ingredients
            elif uid == "Accordion":
                accordion_data = dto.get("accordion", {})
                ingredient_node = accordion_data.get("ingredient", {})
                ingredients = ingredient_node.get("ingredientText", "")
                
            # 4. Fetch product size
            elif uid == "QuickGlanceSummary":
                prod_info = dto.get("productInformation", {})
                size = prod_info.get("Pack Size", "")

            

        # Display all extracted items inline
        print("URLs:", multiple_urls)
        
        print("Ingredients:", ingredients)
        print("Size:", size)

        if description == "":
            description=prd_data['seoAttributes']['metaDescription']
        
        print("Description:", description)
        product_url=response.url
        print('brand', brand)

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
        item['ingredients']=ingredients
        item['multiimage_url']=multiple_urls
        item['qty']= size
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
