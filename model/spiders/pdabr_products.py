import scrapy
import json
from collections import deque
from ..items import ProductItem
import chompjs

import sys
import pyodbc
import re

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class PdabrProductsSpider(scrapy.Spider):
    name = "pdabr_products"
    allowed_domains = ["www.paodeacucar.com", "api.vendas.gpa.digital"]
    api_url = "https://api.vendas.gpa.digital/pa/search/category-page"

    SITE_ID = 1211
    RESULTS_PER_PAGE = 48      # start small; raise it if the API accepts more
    # TEST_LIMIT = 1               # number of categories for a test run; set None for all

    custom_settings = {
        "ROBOTSTXT_OBEY": False,       # check that your use is permitted
        "HTTPERROR_ALLOW_ALL": True,   # parse() sees 4xx/5xx so we can log them
    }

    api_headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json',
        'origin': 'https://www.paodeacucar.com',
        'referer': 'https://www.paodeacucar.com/',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36',
    }

    page_headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'accept-language': 'en-US,en;q=0.9',
        'referer': 'https://www.paodeacucar.com/',
        'user-agent': api_headers['user-agent'],
    }

    seen_products = set()

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def build_payload(self, multi_category, page):
        return {
            'partner': 'linx',
            'page': page,
            'resultsPerPage': self.RESULTS_PER_PAGE,
            'multiCategory': multi_category,
            'sortBy': 'relevance',
            'department': 'ecom',
            'storeId': 461,
            'customerPlus': True,
            'filters': [],
        }

    def api_request(self, multi_category, page, meta):
        payload = self.build_payload(multi_category, page)
        return scrapy.Request(
            self.api_url,
            method="POST",
            headers=self.api_headers,
            body=json.dumps(payload),
            callback=self.parse,
            meta={**meta, "page": page, "multi_category": multi_category},
            dont_filter=True,
        )

    # ------------------------------------------------------------------
    # start
    # ------------------------------------------------------------------
    async def start(self):
        print("######## START REQUESTS ########")

        connection = get_connection()
        cursor = connection.cursor()

        site_id = self.SITE_ID
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        archive_table = site["archive_table"]
        print(category_table)
        print(archive_table)

        # ---- current version ----
        max_vsel = (f"SELECT TOP 1 RecordDate, Version FROM {archive_table} "
                    f"WITH (NOLOCK) ORDER BY RecordDate DESC")
        try:
            cursor.execute(max_vsel)
            max_vrow = cursor.fetchone()
            currentversion = (max_vrow.Version + 1) if max_vrow else 1
            print(f"Current Version: {currentversion}")
        except (pyodbc.ProgrammingError, Exception) as e:
            if "Invalid object name" in str(e):
                currentversion = 1
            else:
                print(f"An unexpected database error occurred: {e}")
                raise

        usdequal = get_conversion_rate(site_code)

        # ---- leaf categories ----
        # top = f"TOP {self.TEST_LIMIT}" if self.TEST_LIMIT else ""
        sql = (
            f"SELECT  SubCategoryID, SubCategoryName, SubCategoryURL, CurrentVersion "
            f"FROM {category_table} WITH (NOLOCK) "
            f"WHERE SubCategoryID NOT IN "
            f"(SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) "
            # if this returns 0 rows, the column is not filled for this site: remove the next line
            f"AND PriceICCategoryID IS NOT NULL "
            f"ORDER BY SubCategoryID"
        )
        cursor.execute(sql)
        rows = cursor.fetchall()
        cursor.close()
        connection.close()
        print("TOTAL CATEGORY URLS:", len(rows))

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
                print(f"ALREADY CATEGORY DOWNLOADED: {category_name} | "
                      f"DB VERSION: {category_version} | CURRENT VERSION: {currentversion}")
                continue

            # https://www.paodeacucar.com/categoria/limpeza/limpeza-de-banheiro
            # -> limpeza|limpeza-de-banheiro
            multi_category = (category_url.split("/categoria/")[-1]
                              .strip("/").replace("/", "|"))
            print(self.build_payload(multi_category, 1))

            meta = {
                "cat_id": cat_id,
                "category_name": category_name,
                "category_url": category_url,
                "currentversion": currentversion,
                "site_id": site_id,
                "site_code": site_code,
                "usdequal": usdequal,
                "category_table": category_table,
            }
            yield self.api_request(multi_category, 1, meta)

    # ------------------------------------------------------------------
    # category API response
    # ------------------------------------------------------------------
    def parse(self, response):
        if response.status != 200:
            self.logger.error("API STATUS %s | payload=%s | body=%r",
                              response.status, response.request.body.decode(),
                              response.text[:500])
            return

        try:
            json_data = json.loads(response.text)
        except ValueError:
            self.logger.error("API did not return JSON: %r", response.text[:300])
            return

        meta = response.meta
        page = meta.get("page", 1)
        product_count = json_data.get("totalProducts") or 0
        products = json_data.get("products") or []

        print("CATEGORY:", meta["category_name"], "| PAGE:", page,
              "| PRODUCTS ON PAGE:", len(products), "| TOTAL:", product_count)

        for p in products:
            product_url = p.get("urlDetails")
            if not product_url:
                continue
            product_url = response.urljoin(product_url)
            if product_url in self.seen_products:
                continue
            self.seen_products.add(product_url)

            yield scrapy.Request(
                product_url,
                headers=self.page_headers,
                callback=self.product_parse,
                meta={
                    "cat_id": meta["cat_id"],
                    "category_name": meta["category_name"],
                    "category_url": meta["category_url"],
                    "currentversion": meta["currentversion"],
                    "site_id": meta["site_id"],
                    "site_code": meta["site_code"],
                    "usdequal": meta["usdequal"],
                    "category_table": meta["category_table"],
                    "product_count": product_count,
                },
            )

        # ---- next page ----
        if products and page * self.RESULTS_PER_PAGE < product_count:
            yield self.api_request(meta["multi_category"], page + 1, meta)

    # ------------------------------------------------------------------
    # product page
    # ------------------------------------------------------------------
    def get_product_ld(self, response):
        for raw in response.xpath('//script[@type="application/ld+json"]/text()').getall():
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            candidates = data if isinstance(data, list) else [data]
            for d in candidates:
                if isinstance(d, dict) and d.get("@type") == "Product":
                    return d
        return None

    def product_parse(self,response):
        print('product_url;', response.url)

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

        script_data=response.xpath('.//script[@type="application/ld+json"]/text()').get()
        # print(script_data)
        if script_data:
            js_data=json.loads(script_data)
            # print(js_data)
            product_url=response.url
            product_id=js_data['sku']
            print(product_id)
            img_url=js_data['image'][0].replace('width=200','width=800')
            print(img_url)
            title=js_data['name']
            print(title)
            stock=js_data['offers'][0]['availability']
            if stock == "InStock":
                is_available = 1
            else:
                is_available = 2
            
            price=js_data['offers'][0]['price']
            print(price)
            multiimage_url='|'.join(js_data['image']).replace('width=200','width=800')
            print(multiimage_url)
            description=response.xpath('.//p[@class="TextComponent-sc-w4b5ef-0 jEuRgq"]/text()').get()
            if description is None:
                description=response.xpath('.//meta[@name="description"]/@content').get()
            print(description)

            unitprice=response.xpath('.//p[@class="TextComponent-sc-w4b5ef-0 hCXypR"]/text()').get()
            if unitprice:
                unitprice=unitprice.replace(',','.')
            print(unitprice)


            ProductCodeName = "SKU"
            ProductCodevalue = product_id

            item = ProductItem()

            item["title"] = title
            item["price"] = price
            item["was_price"] = ''
            item["link"] = product_url
            item["img"] = img_url
            item["sku"] = product_id
            item["ProductCodeName"] = ProductCodeName
            item["ProductCodevalue"] = ProductCodevalue
            item["is_available"] = is_available
            item['brand']= ''
            item['rating']= ''
            item['product_rating'] = ''
            item['product_total_ratings'] = ''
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
            item['unitprice']= unitprice
            

            yield item 





