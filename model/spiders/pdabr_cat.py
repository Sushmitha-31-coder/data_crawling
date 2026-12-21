import scrapy
import json 
from urllib.parse import quote
from ..items import CategoryItem

class PdabrCatSpider(scrapy.Spider):
    name = "pdabr_cat"
    allowed_domains = ["www.paodeacucar.com"]
    start_urls = ["https://www.paodeacucar.com"]

    site_code = "PDABR"
    category_table = "PDABR_Categories"

    # ---- selectors / keys ----
    JSON_SCRIPT = '//script[@id="__NEXT_DATA__"]/text()'
    DOMAIN = "https://www.paodeacucar.com/categoria/"
    URL_KEY = "uiLink"       # or "uiLink" for the clean /alimentos/acougue/... path
    CHILD_KEY = "subCategory"
    # --------------------------

    PREFIX_LEVEL4 = True      # "Carnes - Carne Bovina"; False -> plain "Carne Bovina"
    # --------------------------

    def get_url(self, node):
        path = (node.get(self.URL_KEY) or "").strip().strip("/")
        if not path:
            return None
        return self.DOMAIN + path

    def parse(self, response):
        raw = response.xpath(self.JSON_SCRIPT).get()
        if not raw:
            self.logger.error("__NEXT_DATA__ not found. status=%s body start: %r",
                              response.status, response.text[:300])
            return

        data = json.loads(raw)
        cats = (data.get("props", {}).get("initialProps", {})
                    .get("layoutProps", {}).get("categories"))
        if not cats:
            self.logger.error("categories not found in __NEXT_DATA__")
            return

        n2 = n3 = n4 = 0
        seen = set()

        for cat in cats:
            cat_name = (cat.get("name") or "").strip()
            cat_url = self.get_url(cat)
            if not cat_name or not cat_url or cat_url in seen:
                continue
            seen.add(cat_url)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            # level 2
            for sub in cat.get(self.CHILD_KEY) or []:
                sub_name = (sub.get("name") or "").strip()
                if not sub_name:
                    continue

                sub_subcategories_list = []

                # level 3
                for t in sub.get(self.CHILD_KEY) or []:
                    type_name = (t.get("name") or "").strip()
                    if not type_name:
                        continue

                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": self.get_url(t),
                        "category_level": 3,
                    })
                    n3 += 1

                    # level 4: stored beside its level 3 parent, same list
                    for u in t.get(self.CHILD_KEY) or []:
                        leaf_name = (u.get("name") or "").strip()
                        leaf_url = self.get_url(u)
                        if not leaf_name or not leaf_url:
                            continue
                        sub_subcategories_list.append({
                            "category_name": (f"{type_name} - {leaf_name}"
                                              if self.PREFIX_LEVEL4 else leaf_name),
                            "category_url": leaf_url,
                            "category_level": 4,
                        })
                        n4 += 1

                n2 += 1
                category_item["subcategories"].append({
                    "category_name": sub_name,
                    "category_url": self.get_url(sub),
                    "category_level": 2,
                    "sub_subcategories": sub_subcategories_list,
                })

            yield category_item