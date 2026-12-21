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

class SuperxtraProductsSpider(scrapy.Spider):
    name = "superxtra_products"
    allowed_domains = ["www.superxtra.com"]
    start_urls = ["https://www.superxtra.com/chef-cafe"]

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
        site_id = 1083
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
                # headers=self.headers,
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
        print('response;',response.url)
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

        script_data = response.xpath('//script[contains(text(), "__STATE__ =")]/text()').re_first( '__STATE__ =(.*)')
            # extract_first()r
        # print(script_data)
        variants_json = json.loads(script_data)

        # print(variants_json)
        json_data=json.loads(script_data)
        for key, product in json_data.items():
            # only the main product blocks: "Product:sp-8210" (no "." and no "$")
            if not key.startswith("Product:") or "." in key:
                continue

            try:
                sku_key   = f'{key}.items({{"filter":"ALL"}}).0'
                offer_key = f'${sku_key}.sellers.0.commertialOffer'

                sku   = json_data.get(sku_key, {})
                offer = json_data.get(offer_key, {})

                # image: take the id from the SKU's image list
                img_url = ""
                images = sku.get("images") or []
                if images:
                    image = json_data.get(images[0].get("id"), {})
                    img_url = (image.get("imageUrl") or "").split("?")[0]

                product_url = response.urljoin(product.get("link"))
                title       = product.get("productName")
                brand       = product.get("brand")
                description = product.get("description")
                product_id = sku.get("ean")   # or product.get("productId")
                price       = offer.get("Price")
                qty         = offer.get("AvailableQuantity") or 0
                stock       = "in stock" if qty > 0 else "out of stock"

                print(product_url)
                print(title)
                print(brand)
                print(img_url)
                print(description)
                print(product_id)
                print(price)
                print(stock)
                print("-" * 40)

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
                item['multiimage_url']=''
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
                

            except Exception as e:
                self.logger.error(f"SKIPPED {key}: {type(e).__name__}: {e}")
                continue
        print('---------------------------------------------------------------------')

        next_page=response.xpath('.//link[@rel="next"]/@href').get()
        print(next_page)
        if next_page:
            yield response.follow(url=next_page,  callback=self.parse,meta={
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
            