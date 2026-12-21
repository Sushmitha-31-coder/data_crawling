import json
import re
from collections import deque
from urllib.parse import urlparse, parse_qs

import pyodbc
import scrapy
from scrapy import Selector, signals
from scrapy.exceptions import DontCloseSpider
from scrapy_playwright.page import PageMethod

from ..items import ProductItem
from ..database.db import get_connection
from ..database.site_config import get_site_config, get_conversion_rate


class UzumProductsSpider(scrapy.Spider):
    name = "uzum_products"
    allowed_domains = ["uzum.uz"]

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


    # ------------------------------------------------------------------
    # setup: connect the idle signal, keep a queue of categories
    # ------------------------------------------------------------------
    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        spider = super().from_crawler(crawler, *args, **kwargs)
        crawler.signals.connect(spider.on_idle, signal=signals.spider_idle)
        return spider

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pending_categories = deque()
        self.current_ctx = None
        self.product_counts = {}   # product links found on listing pages
        self.scraped_counts = {}   # products actually scraped (items yielded)

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def pw_request(self, url, ctx, wait_selector, callback):
        return scrapy.Request(
            url,
            callback=callback,
            errback=self.errback,
            meta={
                "ctx": ctx,
                # "playwright": True,
                # "playwright_include_page": True,
                # "playwright_page_methods": [PageMethod("wait_for_selector", wait_selector)],
            },
        )

    def load_categories(self):
        print("######## LOADING CATEGORIES ########")
        site_id = 1132
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        archive_table = site["archive_table"]
        print(site_id, category_table, site["product_table"], archive_table)

        connection = get_connection()
        cursor = connection.cursor()

        max_vsel = (
            f"SELECT TOP 1 RecordDate, Version FROM {archive_table} WITH (NOLOCK) "
            f"ORDER BY RecordDate DESC"
        )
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

        sql = (
            f"SELECT SubCategoryID, SubCategoryName, SubCategoryURL, CurrentVersion "
            f"FROM {category_table} WITH (NOLOCK) "
            f"WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} "
            f"WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL "
            f"ORDER BY SubCategoryID"
        )
        cursor.execute(sql)
        rows = cursor.fetchall()
        cursor.close()
        connection.close()
        print("TOTAL CATEGORY URLS:", len(rows))

        for cat_id, category_name, category_url, category_version in rows:
            if not category_url:
                print(f"SKIPPING CATEGORY: {category_name} - URL is empty")
                continue
            if category_version is not None and category_version >= currentversion:
                print(f"ALREADY DOWNLOADED: {category_name} | DB {category_version} >= {currentversion}")
                continue
            self.pending_categories.append({
                "cat_id": cat_id,
                "category_name": category_name,
                "category_url": category_url,
                "currentversion": currentversion,
                "site_id": site_id,
                "site_code": site_code,
                "usdequal": usdequal,
                "category_table": category_table,
            })

    def next_category_request(self):
        if not self.pending_categories:
            self.current_ctx = None
            return None
        ctx = self.pending_categories.popleft()
        self.current_ctx = ctx
        self.product_counts[ctx["cat_id"]] = 0
        self.scraped_counts[ctx["cat_id"]] = 0
        print("\n=================================================")
        print("STARTING CATEGORY:", ctx["cat_id"], ctx["category_name"], ctx["category_url"])
        print("REMAINING CATEGORIES:", len(self.pending_categories))
        print("=================================================")
        return self.pw_request(ctx["category_url"], ctx, "#category-products a", self.parse)

    def finish_category(self, ctx):
        found = self.product_counts.get(ctx["cat_id"], 0)
        scraped = self.scraped_counts.get(ctx["cat_id"], 0)
        print(f"FINISHED CATEGORY: {ctx['category_name']} | links found: {found} | scraped: {scraped}")

        # nothing scraped = treat as failed, keep the old version so it is retried next run
        if scraped == 0:
            print("NO PRODUCTS SCRAPED, category table NOT updated")
            return

        try:
            connection = get_connection()
            cursor = connection.cursor()
            sql = f"""
                UPDATE {ctx["category_table"]}
                SET CurrentVersion = ?, ActualProductCount = ?
                WHERE SubCategoryID = ?
            """
            values = (ctx["currentversion"], scraped, ctx["cat_id"])
            cursor.execute(sql, values)
            print("CATEGORY UPDATED:", values, "| rows affected:", cursor.rowcount)
            connection.commit()
            cursor.close()
            connection.close()
        except Exception as e:
            print("CATEGORY UPDATE FAILED:", e)

    # ------------------------------------------------------------------
    # one category at a time: runs when ALL requests of the category are done
    # ------------------------------------------------------------------
    def on_idle(self):
        if self.current_ctx:
            self.finish_category(self.current_ctx)
            self.current_ctx = None
        req = self.next_category_request()
        if req:
            self.crawler.engine.crawl(req)   # Scrapy >= 2.13
            raise DontCloseSpider

    # ------------------------------------------------------------------
    # crawl flow
    # ------------------------------------------------------------------
    async def start(self):
        print("######## START ########")
        self.load_categories()
        req = self.next_category_request()
        if req:
            yield req

    async def parse(self, response):
        ctx = response.meta["ctx"]
        print("LISTING PAGE:", response.url)
        # page = response.meta["playwright_page"]

        try:
            html = await page.content()
        finally:
            await page.close()

        sel = Selector(text=html)

        # ---------- product links ----------
        seen = set()
        for href in sel.xpath('//div[@id="category-products"]//a[@target="_blank"]/@href').getall():
            product_url = response.urljoin(href)
            if product_url in seen:
                continue
            seen.add(product_url)
            yield self.pw_request(product_url, ctx, "div.desktop-product-page", self.product_parse)

        self.product_counts[ctx["cat_id"]] = self.product_counts.get(ctx["cat_id"], 0) + len(seen)
        print(f"{len(seen)} products on this page | category total so far: {self.product_counts[ctx['cat_id']]}")

        # ---------- next page ----------
        next_page = sel.xpath(
            '//ul[contains(@class,"pagination")]'
            '//a[contains(@class,"pagination-navigation")]'
            '[contains(normalize-space(.), "Вперёд")]/@href'
        ).get()
        if next_page and seen:
            yield self.pw_request(
                response.urljoin(next_page), ctx, "#category-products a", self.parse
            )
        else:
            print("No more pages for category:", ctx["category_name"])

    async def product_parse(self, response):
        ctx = response.meta["ctx"]
        page = response.meta["playwright_page"]
        try:
            data = await page.evaluate(
                """() => {
                    const root = document.querySelector('div.desktop-product-page') || document;
                    const h1 = root.querySelector('h1');
                    const title = h1 ? h1.innerText.trim() : null;

                    const num = s => { const d = (s || '').replace(/\\D/g, ''); return d ? parseInt(d, 10) : null; };

                    const isStruck = el => {
                        for (let i = 0; i < 4 && el; i++, el = el.parentElement) {
                            if (getComputedStyle(el).textDecorationLine.includes('line-through')) return true;
                        }
                        return false;
                    };

                    const leaves = [...root.querySelectorAll('*')]
                        .filter(e => e.children.length === 0 && /\\d/.test(e.innerText || ''));

                    // old price (struck through)
                    const struckEl = leaves.find(isStruck) || null;
                    const mrp = struckEl ? num(struckEl.innerText) : null;

                    // discounted selling price: non-struck number below the old price, near it
                    let sell = null;
                    if (struckEl) {
                        let box = struckEl.parentElement;
                        for (let i = 0; i < 5 && box && sell === null; i++, box = box.parentElement) {
                            const c = [...box.querySelectorAll('*')]
                                .filter(e => e.children.length === 0 && /\\d/.test(e.innerText || '') && !isStruck(e))
                                .map(e => num(e.innerText))
                                .filter(n => n && n < mrp);
                            if (c.length) sell = c[0];
                        }
                    }

                    // last resort: first "<number> сум" / "<number> so'm" in the page text
                    const tp = (root.innerText || '').match(/(\\d[\\d\\s\\u00a0]*)\\s*(?:сум|сўм|so['’ʻ`]?m)/i);

                    // gallery only: images whose alt is the product title
                    const imgs = [...root.querySelectorAll('img')]
                        .filter(i => i.alt && i.alt.trim() === title && i.src.includes('images.uzum.uz'))
                        .map(i => i.src.replace(/\\/t_[^/]+$/, '/original.jpg'));

                    const descEl = document.querySelector('[data-test-id="block__tab-content"]');

                    return {
                        title,
                        dom_price: sell,
                        dom_mrp: mrp,
                        text_price: tp ? num(tp[1]) : null,
                        desc_dom: descEl ? descEl.innerText.trim() : null,
                        reviews_text: document.querySelector('a[href$="/reviews"]')?.innerText || '',
                        images: [...new Set(imgs)],
                    };
                }"""
            )

            # ---- head data (meta + JSON-LD) from the raw server HTML ----
            try:
                r = await page.request.get(response.url)
                head = Selector(text=await r.text())
            except Exception:
                head = Selector(text=response.text)

            def meta(key):
                return (
                    head.xpath(f'//meta[@property="{key}"]/@content').get()
                    or head.xpath(f'//meta[@name="{key}"]/@content').get()
                )

            # description: JSON-LD -> description block in the DOM -> meta description
            description = None
            for raw in head.xpath('//script[@type="application/ld+json"]/text()').getall():
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                nodes = obj.get("@graph", [obj]) if isinstance(obj, dict) else obj
                for node in nodes:
                    if isinstance(node, dict) and node.get("@type") == "WebPage" and node.get("description"):
                        description = node["description"]
                        break
                if description:
                    break
            description = description or data["desc_dom"] or meta("og:description")

            to_int = lambda s: int(re.sub(r"\D", "", s)) if s and re.search(r"\d", s) else None

            # price: meta (ignore 0) -> discounted DOM price -> text fallback
            price = to_int(meta("product:price:amount")) or data["dom_price"] or data["text_price"]
            mrp_price = data["dom_mrp"] or price

            nums = re.findall(r"\d+(?:\.\d+)?", data["reviews_text"])
            sku = parse_qs(urlparse(response.url).query).get("skuId", [None])[0]

            title = data["title"] or head.xpath("normalize-space(//h1)").get()
            img_url = meta("og:image") or (data["images"][0] if data["images"] else None)
            multi_images = "|".join(data["images"])
            brand = meta("product:brand")
            rating = float(nums[0]) if nums else None
            no_of_rating = int(nums[1]) if len(nums) > 1 else 0
            is_available = 1 if meta("product:availability") == "in stock" else 2

            print(title, price, mrp_price, sku, is_available)

            item = ProductItem()
            item["title"] = title
            item["price"] = price
            item["was_price"] = mrp_price
            item["link"] = response.url
            item["img"] = img_url
            item["sku"] = sku
            item["ProductCodeName"] = "SKU"
            item["ProductCodevalue"] = sku
            item["is_available"] = is_available
            item["brand"] = brand
            item["rating"] = rating
            item["product_rating"] = rating
            item["product_total_ratings"] = no_of_rating
            item["description"] = description
            item["ingredients"] = ""
            item["multiimage_url"] = multi_images
            item["qty"] = ""
            item["cat_id"] = ctx["cat_id"]
            item["category_name"] = ctx["category_name"]
            item["category_url"] = ctx["category_url"]
            item["currentversion"] = ctx["currentversion"]
            item["site_id"] = ctx["site_id"]
            item["site_code"] = ctx["site_code"]
            item["usdequal"] = ctx["usdequal"]
            item["category_table"] = ctx["category_table"]

            self.scraped_counts[ctx["cat_id"]] = self.scraped_counts.get(ctx["cat_id"], 0) + 1
            yield item
        finally:
            await page.close()

    async def errback(self, failure):
        page = failure.request.meta.get("playwright_page")
        if page:
            await page.close()