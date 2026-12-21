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


class CfjoProductsSpider(scrapy.Spider):
    name = "cfjo_products"
    allowed_domains = ["www.hypermax.com.jo"]
    start_urls = ["https://www.hypermax.com.jo"]

    domain="https://www.hypermax.com.jo"
    headers={'accept':'application/json',
        'accept-language':'en-US,en;q=0.9',
        'access-control-allow-credentials':'true',
        'appflavour':'hypermax',
        'appid':'Reactweb',
        'channel':'c4online',
        'content-type':'application/json; charset=utf-8',
        'cookie':'maf-session-id=4A938166-3D1D-4605-8472-13FAA693E799; selectedTabData={"selectedTabId":"137","productType":"ANY","serviceTypes":"SLOTTED|DEFAULT","pagePath":"Homepage_new_theme","pageType":"Homepage","pageId":"4637","pageUid":"scheduled_revamp_test"}; tabInfo=SLOTTED|DEFAULT#ANY,EXPRESS#ANY,ANY#NONFOOD; mafjor-preferred-delivery-area=Khalda - Amman; JSESSIONID=B69A6EA47386EB172041BBEEAFF99A74; _uetsid=7bbaab10c18511f1b4cb39e938b9d0ec; _uetvid=7bbac050c18511f197457b452c775191; _clck=96ufdk%5E2%5Ega3%5E0%5E2470; _clsk=wpxjvl%5E1791349719435%5E1%5E1%5Et.clarity.ms%2Fcollect; future-express-delivery=false; storeInfo=mafjor|en|JOD; AKA_A2=A; ak_bmsc=E9D2D69EC18D0F94229DFB7C57B27106~000000000000000000000000000000~YAAQSZUjF7yqS/CgAQAAcdLZFAGZnSu0MGiFwEHmfTOxRXWgcUqbf0U2LicWGOaE0RhoGUxEcGtUxfR6zUNzkU4w37QhCtEzBVhHGP8OyZH5r2HT1ZFYpIb8lbg3NyxHcl2fguhUdx/5IwV3ARE3qQcXzjMaCvQgsVcnI3pNjXa8HvxBQLduIg72eO4yJWxC4JW/AQI3laWGxzqM1I75IGBwP32PG2wt8N83OQUSSht/1Zx4RhkdSbfhPSHIs5EsbDLhpdPVXfl03zt8IYeSRdtinMD0aWHJ88X/3v8QFdNTLcP9p0lrV2WgeIf9DO7UYa8oAGpdLDBZIloNK5xTwCHYvB+70L1cvn5PIsHL3+rR9EasuTaoUt8ph2UxtJEGT3l2ofT3anfz+hvMuMwfmJ+p; posInfo=food=040_Zone01,nonfood=040_Zone01,express=J11_Zone01',
        'currency':'JOD',
        'env':'prod',
        'hashedemail':'anonymous',
        'if-modified-since':'Tue, 06 Oct 2026 12:57:27 GMT',
        'if-none-match':'W/"aaf18-tQRuWMbK7gG+rEbabLuL7tVeq34"',
        'lang':'en',
        'langcode':'en',
        'latitude':'31.9804777',
        'longitude':'35.8354861',
        'mw_sellerflex_enabled':'false',
        'newrelic':'eyJ2IjpbMCwxXSwiZCI6eyJ0eSI6IkJyb3dzZXIiLCJhYyI6IjMzNTU3MjAiLCJhcCI6IjExMzQ2Njc5MTYiLCJpZCI6ImI1ZGM3MjE2YWU0ZmYwZWIiLCJ0ciI6IjBjNDA0ZWQ1YTZlNzU0MDJkOWJkZTc2ZDM4ODE3YzZkIiwidGkiOjE3OTEzNTExODI2OTJ9fQ==',
        'posinfo':'food=040_Zone01,nonfood=040_Zone01,express=J11_Zone01',
        'priority':'u=1, i',
        'producttype':'ANY',
        'referer':'https://www.hypermax.com.jo/mafjor/en',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'servicetypes':'SLOTTED|DEFAULT',
        'storeid':'mafjor',
        'traceparent':'00-0c404ed5a6e75402d9bde76d38817c6d-b5dc7216ae4ff0eb-01',
        'tracestate':'3355720@nr=0-1-3355720-1134667916-b5dc7216ae4ff0eb----1791351182692',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36',
        'userid':'anonymous',
        'x-maf-account':'hypermax',
        'x-maf-env':'prod',
        'x-maf-revamp':'true',
        'x-maf-tenant':'mafretail',
        'x-requested-with':'XMLHttpRequest'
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
        site_id = 997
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
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse,  meta={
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
        unitprice=prd_data['analytics']['unitPrice']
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
        item['unitprice']= unitprice
        

        yield item 
