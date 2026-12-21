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

class ShpsrProductsSpider(scrapy.Spider):
    name = "shpsr_products"
    allowed_domains = ["www.shoppster.rs"]
    start_urls = ["https://www.shoppster.rs/c/F150102"]

    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'en-US,en;q=0.9,en-IN;q=0.8',
        'cache-control': 'max-age=0',
        'priority': 'u=0, i',
        'sec-ch-ua': '"Microsoft Edge";v="155", "Chromium";v="155", "Not(A:Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'same-origin',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36 Edg/155.0.0.0',
        'cookie': 'PAPVisitorId=Jwk38ZJij87JEWfELyve3lDhaI7t3dMd; PAPVisitorId=Jwk38ZJij87JEWfELyve3lDhaI7t3dMd; _gtmeec=e30%3D; _fbp=fb.1.1791539117464.1706560863; _hjSessionUser_5291494=eyJpZCI6ImYxZDAzNDUxLTFlMTYtNWJlMy1hMmMxLTNkZWQ0OTlkNGI2YSIsImNyZWF0ZWQiOjE3OTE1MzkxMTMwNTYsImV4aXN0aW5nIjp0cnVlfQ==; ROUTE=.api-c79b56cc7-8flxv; scarab.visitor=%222D6B0B4BBCFE3B3F%22; _hjSession_5291494=eyJpZCI6Ijk0MjhhMTk3LTMwYWQtNDc2YS05NDAxLWIwODFkODYxNWQwYiIsImMiOjE3OTE3ODExNjk2MjYsInMiOjAsInIiOjAsInNiIjowLCJzciI6MCwic2UiOjAsImZzIjowLCJzcCI6MH0=; _ga=GA1.1.1911220812.1791782654; _gcl_au=1.1.475093099.1791782693; FPID=FPID2.2.aCvgrmAY7jV%2FvyQkqsev9qhQz3iaHKMM2HW1bz15%2FFI%3D.1791782654; FPAU=1.2.1185139173.1791782693; FPLC=KWhKPMThs%2B297IxiDPPZjpT89Nvnk02u%2FPXRlg1iSVdnYeeTr8sFQrD079zxlTyw69JP2xtEmcbgw1J%2FUI79avOeCdZkEgjDjfk94o%2BBrk5pmDsgCZ8I1sA3kMmTQg%3D%3D; scarab.profile=%225501441%7C1791783230%7C5644216%7C1791782963%7C3729926%7C1791782697%22; __rtbh.lid=%7B%22eventType%22%3A%22lid%22%2C%22id%22%3A%22awCujs5DiMuia9Nmwaia%22%2C%22expiryDate%22%3A%222027-10-12T06%3A42%3A08.506Z%22%7D; FPGSID=1.1791787328.1791787516.G-VRRG6TLL8Z.Nbltx7uC37B36Mdl2gThmw; __rtbh.uid=%7B%22eventType%22%3A%22uid%22%2C%22id%22%3A%22unknown%22%2C%22expiryDate%22%3A%222027-10-12T06%3A45%3A25.301Z%22%7D; _ga_VRRG6TLL8Z=GS2.1.s1791787323$o2$g1$t1791787525$j51$l0$h1084000838',
        }

    domain="https://www.shoppster.rs"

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
        site_id = 1013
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

        product_count=''

        resp_data=response.xpath('.//div[@class="position-relative plp"]')
        for url in resp_data:
            product_url=self.domain+url.xpath('.//a/@href').get()
            print(product_url)
        # print('-------------------------------------------')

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

    
        m = re.search(r"currentPage=(\d+)", response.url)
        page = int(m.group(1)) if m else 1

        next_href = response.xpath(
            f'//ung-pagination//a[contains(@href, "currentPage={page + 1}")]/@href'
        ).get()

        print(next_href)

        if next_href is not None:
            next_page_url=self.domain+str(next_href)
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse,meta={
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
            return
        
        print('No more pages to scrape')
        # print("FINAL PRODUCT COUNT:", product_count, flush=True)

        connection = get_connection()
        cursor = connection.cursor()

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

        cursor.execute(sql, values)
        connection.commit()

        cursor.close()
        connection.close()

    def product_parse(self, response):
        print('product_url:', response.url)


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
        json_data=json.loads(script_data)
        # print(json_data)
        title=json_data['name']
        stock=json_data['offers']['availability'].split('/')[-1]
        brand=json_data['brand']['name']
        price=json_data['offers']['price']
        try:
            mrp_price=json_data['offers']['priceSpecification'][1]['price']
        except:
            mrp_price=''
        print(mrp_price)
        img_url=json_data['image'][0]
        product_url=response.url
        product_id=response.url.split('/')[-1]
        print(product_id)

        images = json_data['image']
        multi_img_urls = []
        for img in images:
            multi_img_urls.append(img)

        multiple_urls = '|'.join(multi_img_urls)
        print(multiple_urls)

        description=response.xpath('.//meta[@property="og:description"]/@content').get()
        print(description)

        if "aggregateRating" in json_data:
            rating=json_data['aggregateRating']['ratingValue']
            rating_count=json_data['aggregateRating']['reviewCount']
            print(rating)
        else:
            rating=""
            rating_count=""
        

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item['brand']= brand
        item['rating']= rating
        item['product_rating'] = rating
        item['product_total_ratings'] = rating_count
        item['description']= description
        item['ingredients']=''
        item['multiimage_url']=multiple_urls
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