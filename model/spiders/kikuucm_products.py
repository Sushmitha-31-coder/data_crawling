import json
import math
import re

import pyodbc
import scrapy

from ..items import ProductItem
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate

PAGE_SIZE = 100  # products per listing page

# keys carried from request to request
CTX_KEYS = [
    "cat_id", "category_name", "category_url", "currentversion", "site_id",
    "site_code", "usdequal", "category_table", "page", "total_pages", "queue",
    "product_count", "scraped", "failed",
]




def set_page(url, page, size):
    """Set page= and pagesize= in the url (adds them if missing)."""
    for key, val in (("pagesize", size), ("page", page)):
        pattern = rf"(?<![A-Za-z]){key}=\d+"
        if re.search(pattern, url):
            url = re.sub(pattern, f"{key}={val}", url)
        else:
            url += ("&" if "?" in url else "?") + f"{key}={val}"
    return url


class KikuucmProductsSpider(scrapy.Spider):
    name = "kikuucm_products"

    # strictly sequential: one category / page / product at a time
    # custom_settings = {
    #     "DOWNLOAD_DELAY": 1,
    #     "CONCURRENT_REQUESTS": 1,
    #     "COOKIES_ENABLED": True,

    # # "USER_AGENT": headers["user-agent"],
    #     "FEED_EXPORT_ENCODING": "utf-8",
    #     "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
    #     "DOWNLOADER_MIDDLEWARES": {
    #         "model.middlewares.ModelDownloaderMiddleware": 543,
    #     },
    # }

    # ------------------------------------------------------------------
    async def start(self):
        print("######## START REQUESTS ########")

        connection = get_connection()
        cursor = connection.cursor()

        self.site_id = 1311
        print("-----------------------------------------------------")
        print(self.site_id)
        site = get_site_config(self.site_id)
        self.site_code = site["site_code"]
        self.category_table = site["category_table"]
        self.archive_table = site["archive_table"]
        print(self.category_table)
        print(self.archive_table)

        # ---- version logic (same as shpbn_products) --------------------
        # next version = latest version in the archive table + 1
        # Forced to 2 by default. Override with: -a version=3
        self.currentversion = int(getattr(self, "version", 1))
        print(f"Current Version (forced): {self.currentversion}")

        self.usdequal = get_conversion_rate(self.site_code)

        sql = (
            f"SELECT  SubCategoryID, SubCategoryName, SubCategoryURL, CurrentVersion "
            f"FROM {self.category_table} WITH (NOLOCK) "
            f"WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {self.category_table} "
            f"WHERE ParentCategoryID IS NOT NULL) "
            f"AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"
        )
        cursor.execute(sql)
        rows = cursor.fetchall()
        print("TOTAL CATEGORY URLS:", len(rows))
        cursor.close()
        connection.close()

        self.categories = iter(rows)

        # only the first category here; the rest are chained after each finishes
        req = self.next_category()
        if req:
            yield req

    # ------------------------------------------------------------------
    def next_category(self):
        for row in self.categories:
            cat_id = row[0]
            category_name = row[1]
            category_url = row[2]
            category_version = row[3]

            print("REQUESTING cat_id:", cat_id)
            print("REQUESTING CATEGORY:", category_name)
            print("URL:", category_url)
            print("----------------------------------------------------------------")

            if not category_url:
                print(f"SKIPPING CATEGORY: {category_name} - URL is empty", flush=True)
                continue

            if category_version is not None and category_version >= self.currentversion:
                print(
                    f"ALREADY CATEGORY DOWNLOADED: "
                    f"{category_name} | "
                    f"DB VERSION: {category_version} | "
                    f"CURRENT VERSION: {self.currentversion}"
                )
                continue

            ctx = {
                "cat_id": cat_id,
                "category_name": category_name,
                "category_url": category_url,
                "currentversion": self.currentversion,
                "site_id": self.site_id,
                "site_code": self.site_code,
                "usdequal": self.usdequal,
                "category_table": self.category_table,
                "page": 1,
                "total_pages": 1,
                "queue": [],
                "product_count": 0,   # totalCount reported by the site
                "scraped": 0,         # products actually crawled
                "failed": False,      # set True if a listing page failed
            }
            return self.listing_request(ctx)

        print("######## ALL CATEGORIES DONE ########")
        return None

    def listing_request(self, ctx):
        url = set_page(ctx["category_url"], ctx["page"], PAGE_SIZE)
        print(f"LISTING PAGE {ctx['page']}: {url}")
        return scrapy.Request(
            url=url,
            callback=self.parse,
            errback=self.listing_error,
            meta=ctx,
            dont_filter=True,
            priority=10,
        )

    def product_request(self, ctx, product_url):
        return scrapy.Request(
            url=product_url,
            callback=self.product_parse,
            errback=self.product_error,
            meta=ctx,
            dont_filter=True,
            priority=10,
        )

    @staticmethod
    def ctx_from(meta):
        return {k: meta[k] for k in CTX_KEYS if k in meta}

    def advance(self, ctx):
        """Next product on this page -> next page -> next category."""
        if ctx["queue"]:
            yield self.product_request(ctx, ctx["queue"].pop(0))
        elif ctx["page"] < ctx["total_pages"]:
            ctx["page"] += 1
            yield self.listing_request(ctx)
        else:
            # no more products and no more pages -> this category is complete
            self.finish_category(ctx)
            req = self.next_category()
            if req:
                yield req

    def finish_category(self, ctx):
        """Mark the category as downloaded (CurrentVersion + ActualProductCount).

        Remove this method's UPDATE if your pipeline already does it.
        """
        print("No more pages to scrape")
        if ctx["failed"]:
            print(f"CATEGORY NOT MARKED (a listing page failed): {ctx['category_name']}",
                  flush=True)
            return

        product_count = ctx["product_count"]
        print("FINAL PRODUCT COUNT:", product_count,
              "| SCRAPED:", ctx["scraped"], flush=True)

        sql = f"""
            UPDATE {ctx['category_table']}
            SET
                CurrentVersion = ?,
                ActualProductCount = ?
            WHERE SubCategoryURL = ?
        """
        values = (ctx["currentversion"], product_count, ctx["category_url"])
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

    # ------------------------------------------------------------------
    def parse(self, response):
        ctx = self.ctx_from(response.meta)
        try:
            json_data = json.loads(response.text)
            product_count = int(json_data["totalCount"])
            prd_data = json_data.get("obj") or []
        except Exception as e:
            print("LISTING PARSE FAILED:", response.url, repr(e))
            ctx["queue"] = []
            ctx["failed"] = True
            ctx["total_pages"] = ctx["page"]       # give up this category
            yield from self.advance(ctx)
            return

        ctx["product_count"] = product_count
        ctx["total_pages"] = math.ceil(product_count / PAGE_SIZE)
        print(f"{ctx['category_name']}: page {ctx['page']}/{ctx['total_pages']} "
              f"| total products {product_count} | on this page {len(prd_data)}")

        if not prd_data:                            # empty page -> stop this category
            ctx["total_pages"] = ctx["page"]

        ctx["queue"] = [
            "https://cm.kikuu.com/product/" + str(p["productId"]) for p in prd_data
        ]
        yield from self.advance(ctx)

    def listing_error(self, failure):
        print("LISTING FAILED:", failure.request.url, repr(failure.value))
        ctx = self.ctx_from(failure.request.meta)
        ctx["queue"] = []
        ctx["failed"] = True
        ctx["total_pages"] = ctx["page"]
        yield from self.advance(ctx)

    def product_error(self, failure):
        print("PRODUCT FAILED:", failure.request.url, repr(failure.value))
        yield from self.advance(self.ctx_from(failure.request.meta))

    # ------------------------------------------------------------------
    def product_parse(self, response):
        print('product_url',response.url)
        ctx = self.ctx_from(response.meta)

        product_url = response.url
        product_id = response.url.split("/")[-1]
        description = response.xpath(
            './/meta[@name="description" and @data-react-helmet="true"]/@content'
        ).get()

        title = response.xpath('.//div[@class="info-name___riKyy"]/text()').get()

        price = response.xpath('.//div[@class="info-price___3AYs3"]/text()').get()
        if price:
            price = price.split("~")[0].replace(',','').replace("CFA", "").strip()
        print(price)

        rating = response.xpath('.//div[@class="score___3OZSf"]/text()').get()
        rating_count = response.xpath('.//div[@class="info-orders___2eMld"]/text()').get()
        print(rating_count)

        img_url = response.xpath('.//img[@class="image___1htLl"]/@src').get()
        print(img_url)

        multi_img_urls = [
            src for src in response.xpath('.//img[@class="image___1htLl"]/@src').getall()
            if src
        ]
        multiple_urls = "|".join(multi_img_urls)
        print(multiple_urls)

        ProductCodeName = "SKU"
        ProductCodevalue = product_id

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item["ProductCodeName"] = ProductCodeName
        item["ProductCodevalue"] = ProductCodevalue
        item["brand"] = ""
        item["rating"] = rating
        item["product_rating"] = rating
        item["product_total_ratings"] = rating_count
        item["description"] = description
        item["ingredients"] = ""
        item["multiimage_url"] = multiple_urls
        item["qty"] = ""
        item["cat_id"] = ctx["cat_id"]
        item["category_name"] = ctx["category_name"]
        item["category_url"] = ctx["category_url"]
        item["currentversion"] = ctx["currentversion"]
        item["site_id"] = ctx["site_id"]
        item["site_code"] = ctx["site_code"]
        item["usdequal"] = ctx["usdequal"]
        item["category_table"] = ctx["category_table"]

        ctx["scraped"] += 1
        yield item                       # finish this product first...
        yield from self.advance(ctx)     # ...then take the next one