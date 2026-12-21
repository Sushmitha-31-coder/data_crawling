import json
import re
from pathlib import Path

import scrapy

from ..items import CategoryItem

_TR = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z',
    'и': 'i', 'й': 'j', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
    'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'c', 'ч': 'ch', 'ш': 'sh',
    'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}


def build_url(title, cat_id):
    """https://uzum.uz/ru/category/<transliterated-title>-<id>"""
    s = ''.join(_TR.get(ch, ch) for ch in (title or '').lower())
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return f"https://uzum.uz/ru/category/{s}-{cat_id}" if s else f"https://uzum.uz/ru/category/{cat_id}"


class UzumCatSpider(scrapy.Spider):
    name = "uzum_cat"
    allowed_domains = ["uzum.uz", "api.uzum.uz"]

    site_code = "UZUM"
    category_table = "UZUM_Categories"

    # ---- CONFIG -------------------------------------------------------------
    # 1) Live API: paste the request URL (and headers if the API needs them) from the Network tab.
    API_URL = "https://api.uzum.uz/api/main/root-categories?eco=false"
    headers = {
    'accept': 'application/json',
    'accept-language': 'ru-RU',
    'authorization': 'Bearer eyJraWQiOiIwcE9oTDBBVXlWSXF1V0w1U29NZTdzcVNhS2FqYzYzV1N5THZYb0ZhWXRNIiwiYWxnIjoiRWREU0EiLCJ0eXAiOiJKV1QifQ.eyJpc3MiOiJVenVtIElEIiwiaWF0IjoxNzk0MjA4MjE5LCJzdWIiOiI3ZGJmMmY0Ni03MTQwLTQwZjAtOTU2MS1iZmExYmEyMDg5YjciLCJhdWQiOlsidXp1bV9hcHBzIiwibWFya2V0L3dlYiJdLCJldmVudHMiOnt9LCJleHAiOjE3OTQyNTE0MTl9.xV3z0mk9m1iMrGdlHAgk8RM79lu5r4K0fjRI8HoJ-5wL90-Hxrd16-K1JMcjKGBEfdpioenEyeNPeqnUm6p2Bw',
    'baggage': 'sentry-environment=production,sentry-release=uzum-market%401.63.2,sentry-public_key=948fdc05a99a018e8d3ab003bee4b5a3,sentry-trace_id=09def516a1e84e3c803790b33c84ab8b,sentry-sample_rate=0.01,sentry-sampled=false',
    'content-type': 'application/json',
    'origin': 'https://uzum.uz',
    'priority': 'u=1, i',
    'referer': 'https://uzum.uz/',
    'sec-ch-ua': '"Not:A-Brand";v="8", "Chromium";v="156", "Google Chrome";v="156"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-site',
    'sentry-trace': '09def516a1e84e3c803790b33c84ab8b-a1d22f142ddea531-0',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36',
    'x-iid': 'b10bb5ce-cef9-458e-bfa0-bd3b25443f48',
        }
    # 2) Offline: the JSON you saved from the API response. Used when API_URL is empty.
    LOCAL_FILE = "uzum_categories.json"
    # -------------------------------------------------------------------------

    async def start(self):
        if self.API_URL:
            yield scrapy.Request(self.API_URL, headers=self.headers, callback=self.parse)
        else:
            path = Path(self.LOCAL_FILE).resolve()
            if not path.exists():
                raise FileNotFoundError(f"Set API_URL or put the API JSON at {path}")
            yield scrapy.Request(path.as_uri(), callback=self.parse, dont_filter=True)

    def parse(self, response):
        data = json.loads(response.text)
        top_list = data["payload"] if isinstance(data, dict) else data
        print(f"TOP LEVEL CATEGORIES FOUND: {len(top_list)}")

        for top in top_list:
            category_item = CategoryItem(
                category_name=top["title"],
                category_url=build_url(top["title"], top["id"]),
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            for sub in top.get("children") or []:
                types = [
                    {
                        "category_name": t["title"],
                        "category_url": build_url(t["title"], t["id"]),
                        "category_level": 3,
                    }
                    for t in sub.get("children") or []
                ]
                category_item["subcategories"].append({
                    "category_name": sub["title"],
                    "category_url": build_url(sub["title"], sub["id"]),
                    "category_level": 2,
                    "subcategories": types,
                })

            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']} "
                  f"({len(category_item['subcategories'])} subcats)")
            yield category_item