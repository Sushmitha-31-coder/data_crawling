import json
from urllib.parse import urljoin

import scrapy

from ..items import CategoryItem


class TikiCatSpider(scrapy.Spider):
    name = "tiki_cat"
    allowed_domains = ["tiki.vn"]

    site_code = "TIKI"
    category_table = "TIKI_Categories"

    API = "https://tiki.vn/api/v2/categories?include=children&parent_id={pid}"
    # parent ids to scrape. 4384 is the one you gave; add more top-level ids here if needed.
    PARENT_IDS = [4384]

    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        },
        "DOWNLOAD_DELAY": 0.5,
    }

    # ---------- helpers ----------
    @staticmethod
    def _url(node):
        path = node.get("url_path") or node.get("full_url_key")
        if not path and node.get("url_key") and node.get("id"):
            path = f"{node['url_key']}/c{node['id']}"
        return urljoin("https://tiki.vn/", path) if path else None

    # ---------- spider ----------
    async def start(self):
        for pid in self.PARENT_IDS:
            yield scrapy.Request(self.API.format(pid=pid), callback=self.parse, meta={"pid": pid})

    def parse(self, response):
        print(response.url)
        data = json.loads(response.text).get("data", [])
        print(f"TOP LEVEL CATEGORIES FOUND: {len(data)}")

        for cat in data:
            category_item = CategoryItem(
                category_name=cat["name"],
                category_url=self._url(cat),
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            for sub in cat.get("children") or []:
                types = [
                    {
                        "category_name": t["name"],
                        "category_url": self._url(t),
                        "category_level": 3,
                    }
                    for t in sub.get("children") or []
                ]
                category_item["subcategories"].append({
                    "category_name": sub["name"],
                    "category_url": self._url(sub),
                    "category_level": 2,
                    "subcategories": types,
                })

            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']} "
                  f"({len(category_item['subcategories'])} subcats)")
            yield category_item