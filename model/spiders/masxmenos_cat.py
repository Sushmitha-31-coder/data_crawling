import json
from urllib.parse import urljoin, urlparse

import scrapy
from ..items import CategoryItem


class MasxmenosCatSpider(scrapy.Spider):
    name = "masxmenos_cat"
    # allowed_domains = ["masxmenos.cr"]
    domine = "https://www.masxmenos.cr"

    site_code = "MASXMENOS"
    category_table = "MASXMENOS_Categories"

    # masxmenos.cr is a VTEX store: the menu is rendered by JavaScript, so XPath on the
    # homepage only sees the level-1 tiles. VTEX serves the whole tree as JSON instead.
    # The trailing 3 = depth (Category > Sub category > Type).
    tree_url = "https://www.masxmenos.cr/api/catalog_system/pub/category/tree/3"

    headers = {
        "accept": "application/json",
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        ),
    }

    async def start(self):

        yield scrapy.Request(self.tree_url, headers=self.headers, callback=self.parse)

    # ------------------------------------------------------------------
    def clean_url(self, url):
        """VTEX sometimes returns another host (…vtexcommercestable.com.br); keep only the path."""
        if not url:
            return None
        path = urlparse(url).path.rstrip("/")
        return urljoin(self.domine, path) if path else None

    def parse(self, response):
        print("############################################")
        print("MASXMENOS CATEGORY SPIDER")
        print("STATUS:", response.status)
        print("URL:", response.url)
        print("############################################")

        tree = json.loads(response.text)
        print("TOTAL MAIN CATEGORIES:", len(tree), flush=True)

        for index, main in enumerate(tree):
            main_name = (main.get("name") or "").strip()
            main_url = self.clean_url(main.get("url"))
            if not main_name or not main_url:
                continue

            print()
            print("============================================")
            print("MAIN CATEGORY")
            print("INDEX:", index)
            print("NAME:", main_name)
            print("URL:", main_url)
            print("PARENT ID: 1")

            subcategories = []
            seen_sub = set()

            # ---------------- LEVEL 2: SUB CATEGORIES ----------------
            for sub in main.get("children") or []:
                sub_name = (sub.get("name") or "").strip()
                sub_url = self.clean_url(sub.get("url"))
                if not sub_name or not sub_url:
                    continue

                sub_key = (sub_name.lower(), sub_url)
                if sub_key in seen_sub:
                    continue
                seen_sub.add(sub_key)

                # ---------------- LEVEL 3: TYPES ----------------
                types = []
                seen_type = set()
                for typ in sub.get("children") or []:
                    type_name = (typ.get("name") or "").strip()
                    type_url = self.clean_url(typ.get("url"))
                    if not type_name or not type_url:
                        continue

                    type_key = (type_name.lower(), type_url)
                    if type_key in seen_type:
                        continue
                    seen_type.add(type_key)

                    print("    SUB-SUB CATEGORY FOUND:", type_name, type_url)
                    types.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                # same rule as the reference spider: no types = sub category is not inserted
                if not types:
                    print(f"NO TYPES FOUND, SKIPPING SUB CATEGORY: {sub_name}")
                    continue

                print("  SUB CATEGORY:", sub_name, sub_url, f"({len(types)} types)")
                subcategories.append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "sub_subcategories": types,
                })

            if not subcategories:
                print(f"NO TYPES UNDER ANY SUB CATEGORY, NOT INSERTING: {main_name}")
                continue

            category_item = CategoryItem(
                category_name=main_name,
                category_url=main_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=subcategories,
            )
            print("SENDING COMPLETED NESTED CATEGORY TO PIPELINE:", main_name, flush=True)
            yield category_item