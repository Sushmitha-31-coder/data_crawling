import re
import json
import scrapy
from urllib.parse import urljoin
from ..items import CategoryItem


class MakeupstoreCatSpider(scrapy.Spider):
    name = "makeupstore_cat"
    allowed_domains = ["makeupstore.uz", "www.makeupstore.uz"]
    start_urls = ["https://makeupstore.uz/"]

    domain = "https://makeupstore.uz"

    site_code = "MAKEUPSTORE"
    category_table = "MAKEUPSTORE_Categories"

    # The whole menu tree is embedded in the home page HTML:
    #   window.__staticQueryClientHydrationData = JSON.parse("{...}")
    #   -> queries -> queryKey ['shop','common','menu'] -> state.data  (nested "items")

    def get_menu(self, html):
        m = re.search(
            r'__staticQueryClientHydrationData\s*=\s*JSON\.parse\(("(?:[^"\\]|\\.)*")\)', html
        )
        if not m:
            return []
        data = json.loads(json.loads(m.group(1)))   # JS string literal -> JSON text -> dict
        for q in data.get("queries", []):
            if q.get("queryKey", [])[:3] == ["shop", "common", "menu"]:
                return q["state"]["data"]
        return []

    @staticmethod
    def is_category(node):
        # skips banners, text blocks, brand links and the "Акции" / "Бренды" links
        return (
            node.get("type") == "category"
            and (node.get("title") or "").strip()
            and node.get("link")
        )

    def build_children(self, nodes, level):
        result = []
        for node in nodes:
            if not self.is_category(node):
                continue
            entry = {
                "category_name": node["title"].strip(),
                "category_url": urljoin(self.domain, node["link"]),
                "category_level": level,
            }
            kids = self.build_children(node.get("items", []), level + 1)
            if level == 2 or kids:
                entry["subcategories"] = kids
            result.append(entry)
        return result

    def parse(self, response):
        print(response.url)
        menu = self.get_menu(response.text)
        print("TOTAL MENU ITEMS:", len(menu))

        for data in menu:
            if not self.is_category(data):
                continue

            cat_name = data["title"].strip()
            cat_url = urljoin(self.domain, data["link"])
            print(cat_name)
            print(cat_url)
            print('-------------------------------')

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                # --- LEVEL 2 (sub-categories) with LEVEL 3 (types) nested inside ---
                subcategories=self.build_children(data.get("items", []), 2),
            )

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item