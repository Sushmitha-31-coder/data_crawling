import json
import re
from urllib.parse import urlencode

import scrapy

from ..items import CategoryItem


class LoiUyCatSpider(scrapy.Spider):
    name = "loiuy_cat"
    allowed_domains = ["loi.com.uy"]

    # Any real page works: the category menu lives in the shared layout.
    start_urls = ["https://loi.com.uy/"]

    domain = "https://loi.com.uy"
    site_code = "LOIUY"
    category_table = "LOIUY_Categories"
    rcuid = "699599111"

    # Let 404 responses reach parse() (the menu is also in the not-found layout)
    handle_httpstatus_list = [404]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,
        "FEED_EXPORT_ENCODING": "utf-8",
        # Better: load this from an environment variable instead of hardcoding it
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def build_url(self, category_id):
        params = {
            "ctrl": "productos",
            "act": "obtenerProductosLoadStone",
            "categoryId": category_id,
            "metodo": "categoryRecommendations-popularByCategoryPath",
            "rcuid": self.rcuid,
        }
        return f"{self.domain}/index.php?{urlencode(params)}"

    @staticmethod
    def fix_text(value):
        """Repair mojibake such as 'ElectrodomÃ©sticos' -> 'Electrodomésticos'."""
        if not isinstance(value, str) or "Ã" not in value:
            return value
        try:
            return value.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return value

    @staticmethod
    def extract_categories(text):
        """Find the first '"categories":[{...}]' array that looks like the menu tree."""
        decoder = json.JSONDecoder()
        for m in re.finditer(r'"categories"\s*:\s*\[\s*\{', text):
            start = text.index("[", m.start())
            try:
                obj, _ = decoder.raw_decode(text, start)
            except ValueError:
                continue
            if (
                isinstance(obj, list)
                and obj
                and isinstance(obj[0], dict)
                and {"id", "title", "href", "children"} <= obj[0].keys()
            ):
                return obj
        return None

    @staticmethod
    def flight_from_html(html):
        """Rebuild the Next.js flight data embedded in HTML <script> tags."""
        chunks = re.findall(
            r'self\.__next_f\.push\(\[1,(".*?")\]\)', html, re.S
        )
        parts = []
        for c in chunks:
            try:
                parts.append(json.loads(c))
            except ValueError:
                continue
        return "".join(parts)

    # ------------------------------------------------------------------ #
    # Spider flow
    # ------------------------------------------------------------------ #
    async def start(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                headers={"RSC": "1"},
                callback=self.parse,
                dont_filter=True,
            )

    def parse(self, response):
        text = response.body.decode("utf-8", errors="replace")
        self.logger.info(
            "status=%s content-type=%s length=%s",
            response.status,
            response.headers.get("Content-Type"),
            len(text),
        )

        # 1) RSC payload (or anything containing the raw JSON)
        cats = self.extract_categories(text)

        # 2) HTML fallback: rebuild flight data from __next_f script chunks
        if not cats and "__next_f" in text:
            cats = self.extract_categories(self.flight_from_html(text))

        if not cats:
            self.logger.error(
                "Category tree not found. status=%s first 300 chars: %r",
                response.status,
                text[:300],
            )
            return

        self.logger.info("Found %s top-level categories", len(cats))

        for cat in cats:
            category_item = CategoryItem(
                category_name=self.fix_text(cat.get("title")),
                category_url=self.build_url(cat.get("id")),
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            for sub in cat.get("children") or []:
                sub_subcategories_list = []
                for t in sub.get("children") or []:
                    sub_subcategories_list.append(
                        {
                            "category_name": self.fix_text(t.get("title")),
                            "category_url": self.build_url(t.get("id")),
                            "category_level": 3,
                        }
                    )

                category_item["subcategories"].append(
                    {
                        "category_name": self.fix_text(sub.get("title")),
                        "category_url": self.build_url(sub.get("id")),
                        "category_level": 2,
                        "sub_subcategories": sub_subcategories_list,
                    }
                )

            yield category_item