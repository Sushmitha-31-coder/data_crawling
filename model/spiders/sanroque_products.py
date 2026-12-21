import json
import scrapy
from ..items import ProductItem
from ..database.db import get_connection
from ..database.site_config import get_site_config, get_conversion_rate


class SanroqueProductsSpider(scrapy.Spider):
    name = "sanroque_products"
    allowed_domains = ["www.sanroque.com.uy"]

    custom_settings = {
        # Identity / headers
        "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        },
        "ROBOTSTXT_OBEY": False,   # set True if the site's robots.txt allows scraping

        # Politeness / speed
        "DOWNLOAD_DELAY": 0.5,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
        "CONCURRENT_REQUESTS": 8,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 4,
        "AUTOTHROTTLE_ENABLED": True,}

    # ------------------------------------------------------------
    # START: load config + ALL categories, then begin with the first
    # ------------------------------------------------------------

    def finish_category(self):
        c = self.cur
        if c["finished"]:
            return
        c["finished"] = True

        print(f"######## CATEGORY DONE: {c['name']} | PRODUCTS: {c['count']}")

        try:
            connection = get_connection()
            cursor = connection.cursor()
            cursor.execute(
                f"UPDATE {self.category_table} "
                f"SET CurrentVersion = ?, ActualProductCount = ? "
                f"WHERE SubCategoryID = ?",
                (self.currentversion, c["count"], c["cat_id"]),
            )
            connection.commit()
            cursor.close()
            connection.close()
        except Exception as e:
            self.logger.error("VERSION UPDATE FAILED for %s | %s", c["name"], e)

        yield from self.next_category()


    async def start(self):
        self.site_id = 1110
        site = get_site_config(self.site_id)
        self.site_code = site["site_code"]
        self.category_table = site["category_table"]
        archive_table = site["archive_table"]
        self.usdequal = get_conversion_rate(self.site_code)

        connection = get_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                f"SELECT TOP 1 RecordDate, Version FROM {archive_table} "
                f"WITH (NOLOCK) ORDER BY RecordDate DESC"
            )
            row = cursor.fetchone()
            self.currentversion = (row.Version + 1) if row else 1
        except Exception as e:
            if "Invalid object name" in str(e):
                self.currentversion = 1
            else:
                raise

        cursor.execute(
            f"SELECT SubCategoryID, SubCategoryName, SubCategoryURL, CurrentVersion "
            f"FROM {self.category_table} WITH (NOLOCK) "
            f"WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {self.category_table} "
            f"WHERE ParentCategoryID IS NOT NULL) "
            f"AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"
        )
        self.categories = list(cursor.fetchall())
        cursor.close()
        connection.close()

        print("TOTAL CATEGORY URLS:", len(self.categories))

        for req in self.next_category():     # no 'yield from' inside async start
            yield req

    # ------------------------------------------------------------
    # NEXT CATEGORY: pick one, request its listing page 1
    # ------------------------------------------------------------
    def next_category(self):
        while self.categories:
            cat_id, name, url, version = self.categories.pop(0)

            if not url:
                print("SKIPPING (no URL):", name)
                continue
            if version is not None and version >= self.currentversion:
                print("ALREADY DOWNLOADED:", name)
                continue

            self.cur = {
                "cat_id": cat_id,
                "name": name,
                "url": url,
                "count": 0,
                "inflight": 1,
                "seen": set(),        # product links already queued in this category
                "finished": False,    # prevents finish_category running twice
            }
            print("\n######## CATEGORY START:", cat_id, name, url)

            yield scrapy.Request(
                f"{url}?js=1&pag=1",
                callback=self.parse,
                cb_kwargs={"page": 1},
                errback=self.on_error,
                dont_filter=True,
            )
            return

        print("######## ALL CATEGORIES DONE ########")

    # ------------------------------------------------------------
    # LISTING PAGE
    # ------------------------------------------------------------
    def parse(self, response, page):
        c = self.cur
        products = response.xpath('.//div[@id="catalogoProductos"]//div[@class="cnt"]')

        new_links = 0
        for p in products:
            href = p.xpath('.//a/@href').get()
            if not href:
                continue
            full = response.urljoin(href)
            if full in c["seen"]:
                continue
            c["seen"].add(full)
            new_links += 1
            c["inflight"] += 1
            yield scrapy.Request(
                full,
                callback=self.product_parse,
                errback=self.on_error,
                dont_filter=True,
            )

        # go to the next page only if this page had at least one NEW product
        if new_links > 0:
            c["inflight"] += 1
            yield scrapy.Request(
                f"{c['url']}?js=1&pag={page + 1}",
                callback=self.parse,
                cb_kwargs={"page": page + 1},
                errback=self.on_error,
                dont_filter=True,
            )

        c["inflight"] -= 1
        if c["inflight"] == 0:
            yield from self.finish_category()

    # ------------------------------------------------------------
    # PRODUCT PAGE
    # ------------------------------------------------------------
    def product_parse(self, response):
        c = self.cur
        try:
            json_data = json.loads(response.xpath('.//div[@id="_jsonDataFicha_"]/text()').get())

            product_id = json_data["producto"]["codigo"]
            title = json_data["producto"]["nombre"]
            brand = json_data["producto"]["marca"]
            img_url = "https:" + json_data["variante"]["img"]["u"]
            is_available = 1 if json_data["variante"]["tieneStock"] is True else 2
            price = json_data["precioMonto"] / 1000
            mrp_price = response.xpath('.//del[@class="precio lista"]//span[@class="monto"]/text()').get()

            image_list = [
                "https:" + h
                for h in response.xpath('.//ul[@class="lst lstThumbs"]//li//a/@href').getall()
            ]

            description = response.xpath(
                'normalize-space(//div[@class="it"][span[@class="tit"][normalize-space()="Descripción"]]//div[@class="text"])'
            ).get() or title
            ingredients = response.xpath(
                'normalize-space(//div[@class="it"][span[@class="tit"][normalize-space()="Ingredientes clave"]]//div[@class="text"])'
            ).get()

            item = ProductItem()
            item["title"] = title
            item["price"] = price
            item["was_price"] = mrp_price
            item["link"] = response.url
            item["img"] = img_url
            item["sku"] = product_id
            item["ProductCodeName"] = "SKU"
            item["ProductCodevalue"] = product_id
            item["is_available"] = is_available
            item["brand"] = brand
            item["description"] = description
            item["ingredients"] = ingredients
            item["multiimage_url"] = "|".join(image_list)
            item["qty"] = ""
            item["cat_id"] = c["cat_id"]
            item["category_name"] = c["name"]
            item["category_url"] = c["url"]
            item["currentversion"] = self.currentversion
            item["site_id"] = self.site_id
            item["site_code"] = self.site_code
            item["usdequal"] = self.usdequal
            item["category_table"] = self.category_table

            c["count"] += 1
            yield item

        except Exception as e:
            self.logger.error("PRODUCT FAILED %s | %s", response.url, e)

        c["inflight"] -= 1
        if c["inflight"] == 0:
            yield from self.finish_category()

    # ------------------------------------------------------------
    # ANY FAILED REQUEST (404, timeout, ...) must still be counted
    # ------------------------------------------------------------
    def on_error(self, failure):
        self.logger.error("REQUEST FAILED: %s", failure.request.url)
        self.cur["inflight"] -= 1
        if self.cur["inflight"] == 0:
            yield from self.finish_category()

    # ------------------------------------------------------------
    # CATEGORY FINISHED: update DB, then go to the next category
    # ------------------------------------------------------------
    # def finish_category(self):
    #     c = self.cur
    #     print(f"######## CATEGORY DONE: {c['name']} | PRODUCTS: {c['count']}")

    #     connection = get_connection()
    #     cursor = connection.cursor()
    #     cursor.execute(
    #         f"UPDATE {self.category_table} SET CurrentVersion = ?, ActualProductCount = ? "
    #         f"WHERE SubCategoryID = ?",
    #         (self.currentversion, c["count"], c["cat_id"]),
    #     )
    #     connection.commit()
    #     cursor.close()
    #     connection.close()

    #     yield from self.next_category()