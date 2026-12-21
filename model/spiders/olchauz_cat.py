import json
from urllib.parse import urljoin, quote
import re
import scrapy

from ..items import CategoryItem

class OlchauzCatSpider(scrapy.Spider):
    name = "olchauz_cat"
    allowed_domains = ["olcha.uz"]
    start_urls = ["https://mobile.olcha.uz/api/v2/categories"]

    site_code = "OLCHAUZ"
    category_table = "OLCHAUZ_Categories"

    domain="https://mobile.olcha.uz/"

    def get_name(self, node):
        # first non-empty value wins: en -> oz -> uz -> ru
        for key in ("name_en", "name_oz", "name_uz", "name_ru"):
            value = node.get(key)
            if value and value.strip():
                return value.strip()
        return None

    def parse(self, response):
        json_data = json.loads(response.text)

        for data in json_data['data']['categories']:
            category_item = CategoryItem(
                category_name=self.get_name(data),
                category_url=self.domain + data['link'],
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            for sub_data in data.get('children', []):
                sub_subcategories_list = []

                for ty_data in sub_data.get('children', []):
                    level4_list = []
                    for sub_ty_data in ty_data.get('children', []):
                        level4_list.append({
                            "category_name": self.get_name(sub_ty_data),
                            "category_url": self.domain + sub_ty_data['link'],
                            "category_level": 4,
                        })

                    sub_subcategories_list.append({
                        "category_name": self.get_name(ty_data),
                        "category_url": self.domain + ty_data['link'],
                        "category_level": 3,
                        "sub_sub_subcategories": level4_list,
                    })

                category_item["subcategories"].append({
                    "category_name": self.get_name(sub_data),
                    "category_url": self.domain + sub_data['link'],
                    "category_level": 2,
                    "sub_subcategories": sub_subcategories_list,
                })

            yield category_item