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



class MetkzProductsSpider(scrapy.Spider):
    name = "metkz_products"
    allowed_domains = ["www.metro-kz.com"]
    start_urls = ["https://shop.metro-kz.com/shop/category/%D0%BF%D1%80%D0%BE%D0%B4%D0%BE%D0%B2%D0%BE%D0%BB%D1%8C%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D1%8B%D0%B5-%D1%82%D0%BE%D0%B2%D0%B0%D1%80%D1%8B/%D0%BC%D1%8F%D1%81%D0%BE/%D0%BC%D1%8F%D1%81%D0%BE-%D0%B7%D0%B0%D0%BC%D0%BE%D1%80%D0%BE%D0%B6%D0%B5%D0%BD%D0%BD%D0%BE%D0%B5"]

    domain="https://shop.metro-kz.com"
    custom_settings = {
        "DOWNLOAD_HANDLERS": {
            "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
            "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
        },
        "TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",
        "PLAYWRIGHT_BROWSER_TYPE": "chromium",
        "PLAYWRIGHT_LAUNCH_OPTIONS": {"headless": False},
    }


    async def start(self):
        category_url='https://shop.metro-kz.com/shop/category/%D0%BD%D0%B5%D0%BF%D1%80%D0%BE%D0%B4%D0%BE%D0%B2%D0%BE%D0%BB%D1%8C%D1%81%D1%82%D0%B2%D0%B5%D0%BD%D0%BD%D1%8B%D0%B5/%D0%BE%D0%B4%D0%BD%D0%BE%D1%80%D0%B0%D0%B7%D0%BE%D0%B2%D1%8B%D0%B5-%D0%BF%D1%80%D0%B8%D0%BD%D0%B0%D0%B4%D0%BB%D0%B5%D0%B6%D0%BD%D0%BE%D1%81%D1%82%D0%B8/%D0%BE%D0%B4%D0%BD%D0%BE%D1%80%D0%B0%D0%B7%D0%BE%D0%B2%D0%B0%D1%8F-%D0%BF%D0%BE%D1%81%D1%83%D0%B4%D0%B0/%D1%81%D1%82%D0%B0%D0%BA%D0%B0%D0%BD%D1%8B-%D0%B8-%D0%B0%D0%BA%D1%81%D0%B5%D1%81%D1%81%D1%83%D0%B0%D1%80%D1%8B'
        yield scrapy.Request(
                category_url,
                # headers=self.headers,
                callback=self.parse,
                meta={
                    # "cat_id": cat_id,
                    # "category_name": category_name,
                    # "category_url": category_url,
                    # "currentversion": currentversion,
                    # "site_id": site_id,
                    # "site_code": site_code,
                    # "usdequal": usdequal,
                    # "category_table": category_table,
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", 'div[class*="col-lg-12"] a', timeout=20000),
                    ],
                },
                dont_filter=True,
            )

    async def parse(self, response):
        page = response.meta["playwright_page"]

        load_more = page.locator("xpath=//a[contains(@class,'mfcss_load-more-articles')]")
        product_xp = '//div[@class="col-lg-12"]//div[@class="well-sm well"][.//a[not(contains(@class,"mfcss_load-more-articles"))]]'
        products = page.locator(f"xpath={product_xp}")
        seen = set()

        try:
            # 1) First batch: products already on the page
            for req in self.build_requests(await page.content(), product_xp, response, seen):
                yield req

            # 2) Click "load more", collect only the newly added products each time
            while await load_more.count() > 0 and await load_more.first.is_visible():
                before = await products.count()

                await load_more.first.scroll_into_view_if_needed()
                await load_more.first.click()

                try:
                    await page.wait_for_function(
                        """([xp, before]) => {
                            const r = document.evaluate(xp, document, null,
                                XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
                            return r.snapshotLength > before;
                        }""",
                        arg=[product_xp, before],
                        timeout=10000,
                    )
                except Exception:
                    break  # no new products loaded

                for req in self.build_requests(await page.content(), product_xp, response, seen):
                    yield req
        finally:
            await page.close()

    def build_requests(self, html, product_xp, response, seen):
        sel = Selector(text=html)
        requests = []
        for card in sel.xpath(product_xp):
            href = card.xpath('.//a/@href').get()
            if not href or href == "#":
                continue
            product_url = response.urljoin(href)
            if product_url in seen:
                continue
            seen.add(product_url)

            requests.append(scrapy.Request(
                product_url,
                callback=self.product_parse,
                meta={
                    "playwright": True,  # remove if the detail page works without JS
                    "playwright_page_methods": [
                        PageMethod("wait_for_selector", "//h1", timeout=20000),
                    ],
                    "listing_url": response.url,
                },
            ))
        return requests
    
    def product_parse(self, response):
        print(response.url)
        ctx = self.ctx_from(response.meta)

        product_url = response.url
        product_id = response.xpath('.//span[@class="subtitleLeftColumn"]//font[@style="vertical-align: inherit;"]/text()').get()
        print(product_id)
        description = (
            response.xpath('//meta[@name="description"]/@content').get()
            or response.xpath('//meta[@property="og:description"]/@content').get()
        )

        print(description)
        title = (
            response.xpath('normalize-space(//h1)').get()
            or response.xpath('//meta[@property="og:title"]/@content').get()
        )
        print(title)
        price_raw = (
            response.xpath('//meta[@property="product:price:amount"]/@content').get()
            or response.xpath('normalize-space((//*[contains(@class,"price")])[1])').get()
        )
        price = None
        if price_raw:
            m = re.search(r'\d[\d\s\xa0.,]*', price_raw)
            if m:
                price = re.sub(r'[\s\xa0]', '', m.group()).replace(',', '.')
        print(price)

        rating = response.xpath('//*[contains(@class,"rating")]//text()[normalize-space()]').get()
        rating_count = response.xpath('//*[contains(@class,"review") or contains(@class,"rating-count")]//text()[normalize-space()]').get()
        print(rating_count)

        img_url = (
            response.xpath('//meta[@property="og:image"]/@content').get()
            or response.xpath('(//img[contains(@class,"product") or contains(@class,"gallery")]/@src)[1]').get()
        )
        print(img_url)

        multi_img_urls = []
        for img in response.xpath('//img[contains(@class,"product") or contains(@class,"gallery")]'):
            image = img.xpath('./@src').get()
            if image:
                multi_img_urls.append(response.urljoin(image))
        multiple_urls = '|'.join(dict.fromkeys(multi_img_urls))  # de-duplicated, order kept
        print(multiple_urls)

        # item = ProductItem()

        # item["title"] = title
        # item["price"] = price
        # item["link"] = product_url
        # item["img"] = response.urljoin(img_url) if img_url else ''
        # item["sku"] = product_id
        # item['brand'] = ''
        # item['rating'] = rating
        # item['product_rating'] = rating
        # item['product_total_ratings'] = rating_count
        # item['description'] = description
        # item['ingredients'] = ''
        # item['multiimage_url'] = multiple_urls
        # item['qty'] = ''
        # item["cat_id"] = ctx["cat_id"]
        # item["category_name"] = ctx["category_name"]
        # item["category_url"] = ctx["category_url"]
        # item["currentversion"] = ctx["currentversion"]
        # item["site_id"] = ctx["site_id"]
        # item["site_code"] = ctx["site_code"]
        # item["usdequal"] = ctx["usdequal"]
        # item["category_table"] = ctx["category_table"]

        # yield item