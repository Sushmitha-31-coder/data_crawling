import scrapy
import json
from ..items import ProductItem
import chompjs
from scrapy import Selector
import sys
import pyodbc
import re
from scrapy_playwright.page import PageMethod

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class ShpbnProductsSpider(scrapy.Spider):
    name = "shpbn_products"
    allowed_domains = ["www.shwapno.com"]
    start_urls = ["https://www.shwapno.com"]


    headers={
        'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language':'en-US,en;q=0.9',
        'cache-control':'max-age=0',
        'cookie':'cuid=6acdd4da2d169e9de1da2439; cf_clearance=SH.FqbhVD0_Retv_7Lb0ndwyRmjWfh7WcLUm9gBcW_w-1791874267-1.2.1.1-tHmvpfK6rh82uwtiJoksy8jvStFhcrc7rOZTUOxEIdr3KyulLAfS55igEqBsA4Oo5nqDMuA7Uh9TvehzFXNmlyiWByMfwXsputglN3DzbGGt0CBUljW5s6d2ju3fjB0HlNFNSSZbXKwGzvdfWU.o8uGtfE4QkMf8edjyjxjoIQHkDkr1p.EFeZtct2Kw9uzmLBRXEdu4BMxmfNuK1LHgQc9Vma_fZNqxj304nfsLldc4fgsEddxcuQNz83_L2k.84iazlsbh2LWEOX9EAucOIhEaIyMPQGGkvBnDvCJkH4AHNNOB2dkjoa8em6A5WK8VjyAloHpM548vORyIgiv0SlmOyQGF0Id62BjGKJGnmfQ; _gcl_au=1.1.1142917065.1791874269; _ga=GA1.1.1935433479.1791874269; _clck=9vguyf%5E2%5Ega9%5E0%5E2477; _fbp=fb.1.1791874269520.958189706448298312; _clsk=khp85v%5E1791874270196%5E1%5E1%5Ei.clarity.ms%2Fcollect; _nc_=true; _ds_=65eb62a4452e887cd78e256b; _ga_3R50MQ1P3H=GS2.1.s1791874269$o1$g1$t1791874442$j47$l0$h0',
        'priority':'u=0, i',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'document',
        'sec-fetch-mode':'navigate',
        'sec-fetch-site':'same-origin',
        'sec-fetch-user':'?1',
        'upgrade-insecure-requests':'1',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36'
            }

    domain = "https://www.shwapno.com"

    custom_settings = {
        "DOWNLOAD_HANDLERS": {
            "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
            "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
        },
        "TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",
        "PLAYWRIGHT_BROWSER_TYPE": "chromium",
        "PLAYWRIGHT_LAUNCH_OPTIONS": {"headless": True},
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
        site_id = 1022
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
                category_url,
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
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", 'div[class*="mb-2.5"] a', timeout=20000),
                    ],
                },
                dont_filter=True,
            )

        cursor.close()
        connection.close()

    async def parse(self, response):

        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")


        page = response.meta["playwright_page"]
        try:
            # scroll until the bottom is reached and no new cards load
            last_count = 0
            for _ in range(200):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(1000)

                count = await page.locator('div[class*="mb-2.5"]:has(a)').count()
                at_bottom = await page.evaluate(
                    "window.innerHeight + window.scrollY >= document.body.scrollHeight - 5"
                )

                if at_bottom and count == last_count:
                    break  # end reached, nothing new loaded
                last_count = count

            # re-read the HTML after scrolling
            sel = Selector(text=await page.content(), base_url=response.url)

            seen = set()
            for card in sel.xpath('//div[contains(@class,"w-1/2") and contains(@class,"mb-2.5")]'):
                price=card.xpath('.//span[contains(@class,"active-price whitespace-nowrap")]/text()').get().replace('m৳','').replace('৳','')#.replace(',','.')
                print(price)
                product_count=''
                href = card.xpath('.//a/@href').get()
                if href:
                    product_url = response.urljoin(href)
                    # if product_url not in seen:
                    #     seen.add(product_url)
                    #     print(product_url)
                    yield scrapy.Request(url=product_url, headers=self.headers, callback=self.product_parse, 
                        meta={
                            "price":price,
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
                        

            print("products collected: %d", len(seen))
        finally:
            await page.close()
    
    def product_parse(self,response):
        print('product_url;',response.url)

        product_count=''
        price = response.meta["price"]
        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")


        title=response.xpath('.//h1[@id="product-name"]/text()').get()
        print(title)
        description=response.xpath('.//meta[@name="description"]/@content').get()
        print(description)
        product_url=response.url
        product_id = response.xpath('normalize-space(substring-after(string(//p[starts-with(normalize-space(.),"SKU")]), ":"))').get()
        print(product_id)
        # Brand name and link
        brand = response.xpath('//span[starts-with(normalize-space(.),"Brand")]/following-sibling::span//a/text()').get()
        print(brand)
        img_url=response.xpath('.//meta[@property="og:image"]/@content').get()
        print(img_url)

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
