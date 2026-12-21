import scrapy
import json
import pyodbc
import re
import sys
from ..items import ProductDetailsItem
from scrapy_playwright.page import PageMethod

# Importing database context utilities exactly like amzproducts.py
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate
from ..database.db import zyte 
from base64 import b64decode
from scrapy.selector import Selector
from twisted.internet import threads


class AmzdetailpageSpider(scrapy.Spider):
    name = "amzdetailpage"
    allowed_domains = ["://amazon.com","www.amazon.com"]
    domain = "https://www.amazon.com"

    custom_settings = {
        'TWISTED_REACTOR': 'twisted.internet.asyncioreactor.AsyncioSelectorReactor',
        'DOWNLOAD_HANDLERS': {
            'http': 'scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler',
            'https': 'scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler',
        },
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/153.0.0.0 Safari/537.36',
        'ROBOTSTXT_OBEY': False,
        'PLAYWRIGHT_FALLBACK': False,
        'CONCURRENT_REQUESTS': 32,
        'DOWNLOAD_DELAY': 0.1
    }

    headers = {
        'Referer': 'https://amazon.com',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/153.0.0.0 Safari/537.36',
        'device-memory': '32',
        'downlink': '10',
        'dpr': '1.25',
        'ect': '4g',
        'rtt': '200',
        'sec-ch-device-memory': '32',
        'sec-ch-dpr': '1.25',
        'sec-ch-ua': '"Google Chrome";v="153", "Not_A Brand";v="8", "Chromium";v="153"',
        'sec-ch-ua-full-version-list': '"Google Chrome";v="153.0.8010.37", "Not_A Brand";v="8.0.0.0", "Chromium";v="153.0.8010.37"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-ch-ua-platform-version': '"19.0.0"',
        'sec-ch-viewport-height': '769',
        'sec-ch-viewport-width': '839',
        'viewport-width': '839'
    }

    def __init__(self, *args, **kwargs):
        super(AmzdetailpageSpider, self).__init__(*args, **kwargs)
        self.scraped_items_batch = []
        self.pending_items = 0

    async def start(self):
        print("######## START REQUESTS ########")
        
        connection = get_connection()
        cursor = connection.cursor()

        site_id = 955
        site = get_site_config(site_id)
        self.product_table = site["product_table"]

        sql = f"SELECT TOP 1 ProductID, ProductURL FROM {self.product_table} WITH (NOLOCK) WHERE ProductURL IS NOT NULL AND ProductURL != '' AND (Description IS NULL OR Description = '')"
        cursor.execute(sql)
        row = cursor.fetchone()
        
        if not row:
            print("No baseline items found matching criteria.")
            cursor.close()
            connection.close()
            return

        product_db_id = row[0]
        product_url = row[1]
        
        cursor.close()
        connection.close()

        self.pending_items = 1 

        yield scrapy.Request(
            url=product_url, 
            headers=self.headers, 
            meta={
                "product_db_id": product_db_id,
                "product_table": self.product_table,
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [
                    PageMethod("wait_for_timeout", 1500),
                    PageMethod("evaluate", """() => {
                        const selectors = ['span.a-button-text', 'input.a-button-input', 'a[href*="dismiss"]', '.cvf-button-input', 'button', 'a'];
                        for (const selector of selectors) {
                            const elements = document.querySelectorAll(selector);
                            for (const el of elements) {
                                const text = (el.innerText || el.value || '').toLowerCase();
                                if (text.includes('continue') || text.includes('shopping')) {
                                    el.click();
                                    return true;
                                }
                            }
                        }
                        return false;
                    }"""),
                    PageMethod("wait_for_timeout", 2000),
                    PageMethod("click", "#nav-global-location-slot"),
                    PageMethod("wait_for_selector", "#GLUXZipUpdateInput"),
                    PageMethod("fill", "#GLUXZipUpdateInput", "33139"),
                    PageMethod("click", "#GLUXZipUpdate"),
                    PageMethod("wait_for_timeout", 1500),
                    PageMethod("evaluate", 'document.querySelector("span.a-button-inner input[type=\'submit\']").click()'),
                    PageMethod("wait_for_timeout", 1500),
                    PageMethod("goto", product_url),
                    PageMethod("wait_for_timeout", 4000),
                ]
            },
            callback=self.parse_first,
            dont_filter=True
        )

    async def parse_first(self, response):
        """Processes the first page data and handles scheduling the rest of the queue."""
        # Fix 1: Properly resolve the generator output of the first item
        async for item_or_request in self.parse(response):
            yield item_or_request
        
        print("######## INITIALIZATION COMPLETE. SCHEDULING REMAINING QUEUE ########")
        
        # Fix 2: Stream remaining items using a decoupled generator block
        async for standard_req in self.stream_remaining_database_rows():
            yield standard_req

    async def stream_remaining_database_rows(self):
        """Streams database items in chunks to avoid memory bottlenecks on Windows"""
        connection = get_connection()
        cursor = connection.cursor()
        
        sql = f"SELECT ProductID, ProductURL FROM {self.product_table} WITH (NOLOCK) WHERE ProductURL IS NOT NULL AND ProductURL != '' AND (Description IS NULL OR Description = '')"
        cursor.execute(sql)
        
        while True:
            rows = cursor.fetchmany(2000)
            if not rows:
                break
                
            for row in rows:
                product_db_id = row[0]
                product_url = row[1]
                
                if not product_url:
                    continue

                yield scrapy.Request(
                    url=product_url, 
                    headers=self.headers, 
                    meta={
                        "product_db_id": product_db_id,
                        "product_table": self.product_table,
                        "playwright": True, 
                    #     "playwright_page_methods": [
                    # PageMethod("wait_for_timeout", 1500),]
                    },
                    callback=self.parse,
                    dont_filter=True
                )

        cursor.close()
        connection.close()


    async def parse(self, response):
        # print(response.text)
        data=response.text

        proxy_ip = response.request.meta.get('proxy')
        print('proxy_ip;', proxy_ip)

        print('-------------------proxy-------------------------')
        product_url=response.url
        # with open('amz_dtl_data.html', 'w', encoding='utf-8') as f1:
        #     f1.write(data)

        print(response.url)
        print("\n======================================")
        print("CURRENT DETAIL PAGE:", response.url)
        print("STATUS:", response.status)
        print("======================================")

        product_db_id = response.meta["product_db_id"]
        print('------------product_db_id---------------------')
        print(product_db_id)
        product_table = response.meta["product_table"]
        page = response.meta.get("playwright_page")
        
        try:
            img_url=response.xpath('.//div[@id="imgTagWrapperId"]/img/@src').get().split('/')[-1].split('.')[-3]
            print(img_url)
            img_url='https://m.media-amazon.com/images/I/'+str(img_url)+'.SX700_SY700.jpg'
            # print(img_url)
        except:
            img_url=""
        print(img_url)
        try:
            company_name=response.xpath('.//div[@class="a-section a-spacing-none"]/a[@class="a-link-normal"]/text()').get().replace('Brand:','').strip().replace('Visit the','').replace('Store','').replace('\n','').replace('"','').replace("'","").strip().encode('ascii', 'ignore').decode('ascii').replace("'","").replace("'","").replace('*','').strip()
            
        except:
            company_name=''
        print(company_name)
        try:
            product_title=response.xpath('.//span[@id="productTitle"]/text()').get().replace('{',' ').replace('}','').strip().replace('\n','').replace('"','').replace("'","").strip().encode('ascii', 'ignore').decode('ascii').replace("'","").replace("'","").replace('*','').strip()
            # print(product_title)

        except:
            product_title=''
        print(product_title)
        
        try:
            product_id=str(product_url).split('/')[5].strip()
            # print(product_id)
            productid_len=len(product_id)
            if productid_len !=10:
                product_id=str(product_url).split('/')[4].strip()
                      
        except:
            product_id=''
        print(product_id)

        size_data = response.xpath('//span[@id="inline-twister-expanded-dimension-text-size_name"]/text()').get()
        if size_data:
            size_data = size_data.strip()

        print(size_data)
        
        # 1. Product Price (Extracts "43.58")
        product_price = response.xpath('(.//p[contains(@class, "a-spacing-small")]/span[contains(@class, "a-text-bold")])[1]/text()').re_first(r'\d+\.\d+')
        print(product_price)
        # 2. MRP / List Price (Extracts "48.98")
        mrp_price = response.xpath('(.//p[@id="pqv-price-list-price"]//span[contains(@class, "a-text-strike")])[1]/text()').re_first(r'\d+\.\d+')
        print(mrp_price)
        # 3. Unit Price (Extracts "$25.64 / fluid ounce")
        try:
            unit_price = response.xpath('(.//p[contains(@class, "a-spacing-small")])[1]/text()').re_first(r'\(\s*([^)]+)\s*\)').replace('$','')
        except:
            unit_price=""
        print(unit_price)

        rating = response.xpath('.//div[@id="averageCustomerReviews"]//span[@id="acrPopover"]/@title').re_first(r'\d+\.\d+')
        print(rating)
        # 2. Number of Reviews / Review Count (Extracts "74")
        review_count = response.xpath('.//span[@id="acrCustomerReviewText"]/text()').re_first(r'\d+')
        print(review_count)
        img_data=response.xpath('.//div[@id="altImages"]//li')
        
        multi_img_url=[]
        for imgs in img_data:
            multi_img=imgs.xpath('.//img/@src').get()
            if multi_img: 
                img_src=multi_img.split('/')[-1].split('.')[-3]
            full_url ='https://m.media-amazon.com/images/I/'+str(img_src)+'.SX700_SY700.jpg'
            print(full_url )
            multi_img_url.append(full_url )

        final_joined_string = "|".join(multi_img_url)
        print(final_joined_string)

        ingredients = response.xpath('//h4[contains(text(), "Ingredients")]/following-sibling::p/text()').get()
        if ingredients:
            ingredients = ingredients.strip()

        print('----------------- Processing Specifications & Details -------------------------')
        
        # A set to track processed labels and avoid duplicating data between both layout styles
        seen_labels = set()
        consolidated_details = []

        # =====================================================================
        # METHOD 1: Process Table Structures (Old layout variation)
        # =====================================================================
        tables_selectors = response.xpath(
            '//div[@id="features_and_specs"]//table//tr | '
            '//table[@id="productDetails_techSpec_section_1"]//tr | '
            '//div[@id="prodDetails"]//table[contains(@class, "prodDetTable")]//tr'
        )
        
        for row in tables_selectors:
            label = row.xpath('.//th/text() | .//td[contains(@class, "label")]/text()').get(default="").strip()
            value = row.xpath('.//td/text() | .//td[contains(@class, "value")]/text() | .//td[contains(@class, "prodDetAttrValue")]/text()').get(default="").strip()
            
            # Clean structure formatting and orientation control markers
            label = label.replace("\n", "").replace(":", "").replace("‏", "").replace("‎", "").strip()
            label = re.sub(r'\s+', ' ', label)
            value = " ".join(value.split()).replace("‏", "").replace("‎", "").strip()
            
            if label and value and label.lower() not in seen_labels and "customer reviews" not in label.lower():
                seen_labels.add(label.lower())
                consolidated_details.append(f"<strong>{label}:</strong> {value}<br>")

        # =====================================================================
        # METHOD 2: Process Bullet List Structures (New layout variation)
        # =====================================================================
        bullets_selectors = response.xpath(
            '//div[contains(@id, "detailBullets") or contains(@class, "detail-bullets")]//li | '
            '//div[@id="productDetails_db_sections"]//li | '
            '//div[@id="prodDetails"]//div[contains(@class, "col")]//li'
        )
        
        for row in bullets_selectors:
            # Grabs standard bold wrappers or the first visible span content block
            label = row.xpath('.//span[contains(@class, "a-text-bold")]/text() | .//span/text()').get(default="").strip()
            # Grabs matching text value configurations distributed across sibling elements
            value_parts = row.xpath('.//span[not(contains(@class, "a-text-bold")) and @class=""]/text() | .//span[not(contains(@class, "a-text-bold"))]/text() | ./text()').getall()
            value_text = " ".join([v.strip() for v in value_parts if v.strip()])
            
            # Clean invisible character bytes, text directions, and syntax formatting
            label = label.replace(":", "").replace("‏", "").replace("‎", "").replace("\n", "").strip()
            label = re.sub(r'\s+', ' ', label)
            value_text = value_text.replace(":", "").replace("‏", "").replace("‎", "").strip()
            value_text = re.sub(r'\s+', ' ', value_text)
            
            if label and value_text and label.lower() not in seen_labels and not any(x in label.lower() for x in ["item details", "customer reviews"]):
                seen_labels.add(label.lower())
                consolidated_details.append(f"<strong>{label}:</strong> {value_text}<br>")

        # Wrap the parsed dataset cleanly into a single structured string line
        single_field_data = "<h3>Product Details</h3> " + " ".join(consolidated_details) if consolidated_details else ""

        print(single_field_data)


        item = ProductDetailsItem()
        item['product_id']=product_db_id
        item["title"] = product_title
        item["price"] = product_price
        item['unitprice']= unit_price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item['brand']= company_name
        item['rating']= rating
        item['product_rating'] = rating
        item['product_total_ratings'] = review_count
        item['description']= single_field_data
        item['ingredients']=ingredients
        item['multiimage_url']=final_joined_string
        item['qty']= size_data
        item["product_table"] = product_table

        yield item 

        page = response.meta.get("playwright_page")
        if page:
            await page.close()