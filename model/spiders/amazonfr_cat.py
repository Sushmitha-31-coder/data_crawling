import scrapy
from urllib.parse import urljoin
from ..items import CategoryItem


class AmazonfrCatSpider(scrapy.Spider):
    name = "amazonfr_cat"
    allowed_domains = ["www.amazon.fr"]
    start_urls = ["https://www.amazon.fr/-/en/ref=nav_logo"]

    CATEGORIES = [
        {"category": "Baby", "url": "https://www.amazon.fr/s/ref=nb_sb_noss?url=search-alias%3Dbaby&field-keywords=&crid=JDD3MI8SOHUH&sprefix=%2Cbaby%2C255"},
        {"category": "Beauty", "url": "https://www.amazon.fr/b?node=197858031"},
        {"category": "Grocery", "url": "https://www.amazon.fr/b?node=3635788031"},
        {"category": "Health & Personal Care", "url": "https://www.amazon.fr/b?node=197861031"},
        {"category": "Pet Supplies", "url": "https://www.amazon.fr/s/ref=nb_sb_noss?url=search-alias%3Dpets&field-keywords=&crid=LLL0Y8P3T7IU&sprefix=%2Cpets%2C246"},
        ]
    
    # CATEGORIES = [
    #     {"category": "Beauty", "url": "https://www.amazon.fr/b?node=197858031"},
    #     ]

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

    domain="https://www.amazon.fr"
    site_code = "AMZNFR"
    category_table = "AMZNFR_Categories"
    domain = "https://www.amazon.fr"

    # ------------------------------------------------------------------ #
    # Level 1: main categories
    # ------------------------------------------------------------------ #
    async def start(self):
        for row in self.CATEGORIES:
            yield scrapy.Request(
                url=row["url"],
                callback=self.parse,
                meta={"cat_name": row["category"]},
            )
    def parse(self, response):
        """Main category page -> find level-2 subcategories in the sub-nav."""
        cat_name = response.meta["cat_name"]
        cat_url = response.url
        print("---------------------------------------")
        print(cat_name, cat_url)

        category_item = CategoryItem(
            category_name=cat_name,
            category_url=cat_url,
            parent_id=1,
            category_table=self.category_table,
            category_level=1,
            subcategories=[],  # filled by downstream callbacks
        )

        nodes = response.xpath('.//div[@id="nav-subnav"]//li[contains(@class,"subnav-li")]')

        sub_cat_requests = []
        seen = set()
        for node in nodes:
            sub_name = node.xpath(".//a/span/text()").get()
            sub_href = node.xpath(".//a/@href").get()
            if not sub_name or not sub_href:
                continue
            sub_name = sub_name.strip()
            sub_url = urljoin(self.domain, sub_href)

            key = (sub_name.lower(), sub_url)
            if key in seen:
                continue
            seen.add(key)
            sub_cat_requests.append((sub_name, sub_url))

        if not sub_cat_requests:
            print(f"NO SUB CATEGORIES FOUND FOR: {cat_name}")
            yield category_item
            return

        # Crawl subcategories sequentially so they nest into one item
        yield self._sub_request(category_item, sub_cat_requests, 0)

    # ------------------------------------------------------------------ #
    # Level 2 -> Level 3
    # ------------------------------------------------------------------ #
    def _sub_request(self, category_item, sub_requests, idx):
        name, url = sub_requests[idx]
        return scrapy.Request(
            url=url,
            callback=self.parse_sub_sub_categories,
            errback=self.sub_errback,
            meta={
                "item": category_item,
                "sub_requests": sub_requests,
                "current_index": idx,
                "current_sub_name": name,
                "current_sub_url": url,
            },
            dont_filter=True,
        )

    def _next_or_finish(self, category_item, sub_requests, idx):
        next_idx = idx + 1
        if next_idx < len(sub_requests):
            yield self._sub_request(category_item, sub_requests, next_idx)
        else:
            print()
            print("SENDING COMPLETED NESTED CATEGORY TO PIPELINE:",
                  category_item["category_name"], flush=True)
            yield category_item

    def parse_sub_sub_categories(self, response):
        print("sub_cat_url", response.url)
        meta = response.meta
        category_item = meta["item"]
        sub_requests = meta["sub_requests"]
        idx = meta["current_index"]
        sub_name = meta["current_sub_name"]
        sub_url = meta["current_sub_url"]

        type_details = response.xpath(
            './/li[contains(@class,"apb-browse-refinements-indent-2")]'
        )

        sub_subcategories_data = []
        seen = set()

        for type_data in type_details:
            href = type_data.xpath(".//a/@href").get()
            type_name = type_data.xpath('.//span[@dir="auto"]/text()').get()
            if not href or not type_name:
                continue
            type_name = type_name.strip()

            base = urljoin(self.domain, href).split("&rnid")[0]
            sep = "&" if "?" in base else "?"
            type_url = f"{base}{sep}s=popularity-rank&fs=true"

            key = (type_name.lower(), type_url)
            if key in seen:
                continue
            seen.add(key)

            print("    SUB-SUB CATEGORY FOUND")
            print("    NAME:", type_name)
            print("    URL:", type_url)

            sub_subcategories_data.append({
                "category_name": type_name,
                "category_url": type_url,
                "category_level": 3,
            })

        category_item["subcategories"].append({
            "category_name": sub_name,
            "category_url": sub_url,
            "category_level": 2,
            "sub_subcategories": sub_subcategories_data,
        })

        yield from self._next_or_finish(category_item, sub_requests, idx)

    def sub_errback(self, failure):
        """If one subcategory page fails, skip it and keep the chain going."""
        meta = failure.request.meta
        self.logger.warning("Failed sub category %s: %r",
                            meta.get("current_sub_url"), failure.value)
        category_item = meta["item"]
        category_item["subcategories"].append({
            "category_name": meta["current_sub_name"],
            "category_url": meta["current_sub_url"],
            "category_level": 2,
            "sub_subcategories": [],
        })
        yield from self._next_or_finish(
            category_item, meta["sub_requests"], meta["current_index"]
        )