import scrapy
import pyodbc
from scrapy_playwright.page import PageMethod

from ..items import ProductItem
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class AmzproductsSpider(scrapy.Spider):
    name = "amzproducts"
    allowed_domains = ["www.amazon.com", ]
    domain = "https://www.amazon.com"

    # custom_settings = {
    #     'TWISTED_REACTOR': 'twisted.internet.asyncioreactor.AsyncioSelectorReactor',
    #     'DOWNLOAD_HANDLERS': {
    #         'http': 'scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler',
    #         'https': 'scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler',
    #     },
    #     'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/153.0.0.0 Safari/537.36 Edg/153.0.0.0',
    #     'ROBOTSTXT_OBEY': False,
    #     'PLAYWRIGHT_FALLBACK': False,
    #     # one request at a time -> one category is fully finished before the next starts
    #     'CONCURRENT_REQUESTS': 1,
    #     'CONCURRENT_REQUESTS_PER_DOMAIN': 1,
    # }

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

    # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
        'accept-language': 'en-US,en;q=0.9',
        'Upgrade-Insecure-Requests': '1',
        'sec-ch-ua': '"Microsoft Edge";v="153", "Not_A Brand";v="8", "Chromium";v="153"',
        'sec-ch-ua-platform': '"Windows"',
        'Cookie': 'i18n-prefs=USD; lc-main=en_US; session-id=139-4609558-9885509; session-id-time=2082787201l; skin=noskin; csm-sid=988-5509123-4560955; ubid-main=131-8957462-8835509;',
    }

    # ------------------------------------------------------------------
    async def start(self):
        print("######## START REQUESTS ########")

        self.site_id = 955
        site = get_site_config(self.site_id)
        self.site_code = site["site_code"]
        self.category_table = site["category_table"]
        self.archive_table = site["archive_table"]

        connection = get_connection()
        cursor = connection.cursor()

        max_vsel = (
            f"SELECT TOP 1 RecordDate, Version FROM {self.archive_table} "
            f"WITH (NOLOCK) ORDER BY RecordDate DESC"
        )
        try:
            cursor.execute(max_vsel)
            max_vrow = cursor.fetchone()
            self.currentversion = (max_vrow.Version + 1) if max_vrow else 1
            print(f"Current Version: {self.currentversion}")
        except (pyodbc.ProgrammingError, Exception) as e:
            if "Invalid object name" in str(e):
                self.currentversion = 1
            else:
                print(f"An unexpected database error occurred: {e}")
                raise

        self.usdequal = get_conversion_rate(self.site_code)
        #--------------------------------------------------------------------------------------------------
        sql = (
            f"SELECT SubCategoryID, SubCategoryName, SubCategoryURL, CurrentVersion "
            f"FROM {self.category_table} WITH (NOLOCK) "
            f"WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {self.category_table} "
            f"WHERE ParentCategoryID IS NOT NULL) "
            f"AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"
        )
        cursor.execute(sql)
        rows = cursor.fetchall()
        #-------------------------------------------------

        # names = ["Instant noodles", "ready meals", "soups", "bouillon"]
        # placeholders = ",".join("?" * len(names))

        # sql = (
        #     f"SELECT SubCategoryID, SubCategoryName, SubCategoryURL, CurrentVersion "
        #     f"FROM {self.category_table} WITH (NOLOCK) "
        #     f"WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {self.category_table} "
        #     f"WHERE ParentCategoryID IS NOT NULL) "
        #     f"AND PriceICCategoryID IS NOT NULL "
        #     f"AND LTRIM(RTRIM(SubCategoryName)) IN ({placeholders}) "
        #     f"ORDER BY SubCategoryID"
        # )
        # cursor.execute(sql, names)
        # rows = cursor.fetchall()
        #-----------------------------------------------------------
                
        print("TOTAL CATEGORY URLS:", len(rows))
        cursor.close()
        connection.close()

        self.categories = iter(rows)

        # only the first category here; the rest are chained from parse()
        req = self.next_category()
        if req:
            yield req

    # ------------------------------------------------------------------
    def next_category(self):
        """Take the next unfinished category from the table and build its request."""
        for row in self.categories:
            cat_id, category_name, category_url, category_version = row[0], row[1], row[2], row[3]

            print("REQUESTING CATEGORY:", category_name)
            print("URL:", category_url)
            if not category_url:
                print(f"SKIPPING CATEGORY: {category_name} - URL is empty", flush=True)
                continue
            if category_version is not None and category_version >= self.currentversion:
                print(f"ALREADY CATEGORY DOWNLOADED: {category_name} | "
                      f"DB VERSION: {category_version} | CURRENT VERSION: {self.currentversion}")
                continue

            return scrapy.Request(
                url=category_url,
                headers=self.headers,
                meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": self.currentversion,
                    "site_id": self.site_id,
                    "site_code": self.site_code,
                    "usdequal": self.usdequal,
                    "category_table": self.category_table,

                    # "playwright": True,
                    # "playwright_include_page": True,
                    # "playwright_page_methods": [
                    #     PageMethod("wait_for_timeout", 1000),
                    #     # 1. open the "Deliver to" modal
                    #     PageMethod("click", "#nav-global-location-slot"),
                    #     PageMethod("wait_for_selector", "#GLUXZipUpdateInput"),
                    #     # 2. zip code (Irving 75014)
                    #     PageMethod("fill", "#GLUXZipUpdateInput", "75014"),
                    #     # 3. apply
                    #     PageMethod("click", "#GLUXZipUpdate"),
                    #     PageMethod("wait_for_timeout", 1000),
                    #     # 4. confirm/continue
                    #     PageMethod("evaluate", 'document.querySelector("span.a-button-inner input[type=\'submit\']").click()'),
                    #     PageMethod("wait_for_timeout", 1000),
                    #     # 5. reload the category url with the location applied
                    #     PageMethod("goto", category_url),
                    #     PageMethod("wait_for_timeout", 4000),
                    # ],
                },
                callback=self.parse,
                errback=self.handle_error,
                dont_filter=True,
                # priority=10,
            )

        print("######## ALL CATEGORIES DONE ########")
        return None

    async def handle_error(self, failure):
        """A page failed: close the browser page, skip the rest of this category
        (it is NOT marked as downloaded) and move on to the next one."""
        print("REQUEST FAILED:", failure.request.url, repr(failure.value), flush=True)
        # page = failure.request.meta.get("playwright_page")
        # if page:
        #     try:
        #         await page.close()
        #     except Exception:
        #         pass
        req = self.next_category()
        if req:
            yield req

    # ------------------------------------------------------------------
    async def parse(self, response):
        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
        print("======================================")

        meta = response.meta
        cat_id = meta["cat_id"]
        category_name = meta["category_name"]
        category_url = meta["category_url"]
        currentversion = meta["currentversion"]
        site_id = meta["site_id"]
        site_code = meta["site_code"]
        usdequal = meta["usdequal"]
        category_table = meta["category_table"]
        # page = meta.get("playwright_page")

        # keep the count read on the first page of the category
        product_count = meta.get("product_count")
        if not product_count:
            raw_count = response.xpath('.//h2[@class="a-size-base a-spacing-small a-spacing-top-small a-text-normal"]//span/text()').get()
            if raw_count is not None:
                product_count = raw_count.split('over')[-1].replace('results for', '').replace('results', '').strip()
            else:
                product_count = ""
        print("PRODUCT COUNT:", product_count)

        response_data = response.xpath('.//div[@class="s-main-slot s-result-list s-search-results sg-row"]//div[@data-component-type="s-search-result"]')

        for data in response_data:
            product_id = data.xpath('.//@data-asin').get()
            if not product_id:
                continue

            try:
                product_title = data.xpath('.//h2[@class="a-size-base-plus a-spacing-none a-color-base a-text-normal"]/span/text()').get().strip()
            except Exception:
                product_title = ''

            img_url = data.xpath('.//img/@src').get() or ""
            desc = data.xpath('.//div[@class="a-row a-size-base a-color-secondary"]//span/text()').get()
            if desc is None:
                desc=product_title +" with "+product_id

            try:
                rating = data.xpath('.//div[@data-cy="reviews-block"]//div[@class="a-row a-size-small"]//span/text()').get().strip()
            except Exception:
                rating = ''

            try:
                num_of_rating = data.xpath('.//div[@data-cy="reviews-block"]//a[@class="a-link-normal s-underline-text s-underline-link-text null s-link-style"]/@aria-label').get().replace('ratings', '').replace(',', '').strip()
            except Exception:
                num_of_rating = ''

            href = data.xpath('.//a[@class="a-link-normal s-no-outline"]/@href').get()
            product_url = 'https://www.amazon.com' + href if href else ''

            try:
                final_price = data.xpath('.//span[@class="a-price"]/span[@class="a-offscreen"]/text()').get()
                if final_price:
                    final_price = final_price.strip().replace(',', '').replace('$', '').replace('INR', '').strip()
                else:
                    final_price = 'Price Not Available'
            except Exception:
                final_price = 'Price Not Available'

            try:
                unit_price = data.xpath('.//span[@class="a-price a-text-price"]/span[@class="a-offscreen"]/text()').get().replace(',', '').replace('$', '').replace('INR', '').strip()
            except Exception:
                unit_price = ''

            print(product_id)
            print(final_price)
            ProductCodeName = "SKU"
            ProductCodevalue = product_id
            print('------------------------------')
            item = ProductItem()
            item["title"] = product_title
            item["price"] = final_price
            item['unitprice'] = unit_price
            item["link"] = product_url
            item["img"] = img_url
            item["sku"] = product_id
            item["ProductCodeName"] = ProductCodeName
            item["ProductCodevalue"] = ProductCodevalue
            item['brand'] = ""
            item['rating'] = rating
            item['product_rating'] = rating
            item['product_total_ratings'] = num_of_rating
            item['description'] = desc
            item['ingredients'] = ""
            item['multiimage_url'] = ""
            item['qty'] = ""
            item["cat_id"] = cat_id
            item["category_name"] = category_name
            item["category_url"] = category_url
            item["currentversion"] = currentversion
            item["site_id"] = site_id
            item["site_code"] = site_code
            item["usdequal"] = usdequal
            item["category_table"] = category_table

            yield item

        # if page:
        #     await page.close()s

        # ---------------- pagination of the SAME category ----------------
        next_page = response.xpath('.//span[@class="s-pagination-strip"]//a[starts-with(@aria-label,"Go to next page")]/@href').get()
        print("NEXT PAGE:", next_page)

        if next_page is not None:
            next_page_url = self.domain + next_page
            print("scraping page:", next_page_url)
            yield scrapy.Request(
                url=next_page_url,
                headers=self.headers,
                meta={
                    # "playwright": True,
                    # "playwright_include_page": True,
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    "product_count": product_count,
                },
                callback=self.parse,
                errback=self.handle_error,
                dont_filter=True,
                # priority=10,
            )
            return

        # ---------------- category finished: mark it, then next category ----------------
        print('No more pages to scrape')
        print("FINAL PRODUCT COUNT:", product_count, flush=True)

        sql = f"""
            UPDATE {category_table}
            SET
                CurrentVersion = ?,
                ActualProductCount = ?
            WHERE SubCategoryURL = ?
        """
        values = (currentversion, product_count, category_url)
        print("SQL QUERY:", sql, flush=True)
        print("VALUES:", values, flush=True)

        connection = get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, values)
            connection.commit()
            cursor.close()
        finally:
            connection.close()

        # only now take the next category from the table
        req = self.next_category()
        if req:
            yield req
