import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class SuperxtraCatSpider(scrapy.Spider):
    name = "superxtra_cat"
    allowed_domains = ["www.superxtra.com"]
    start_urls = ["https://www.superxtra.com/_v/segment/graphql/v1?workspace=master&maxAge=medium&appsEtag=remove&domain=store&locale=es-PA&__bindingId=fd1f8825-a7b5-4c1f-8de4-d78e26de0d5c&operationName=searchCategories&variables=%7B%7D&extensions=%7B%22persistedQuery%22%3A%7B%22version%22%3A1%2C%22sha256Hash%22%3A%22a177aec9aa6515ac6bf92c713f875101127ad494ad82b8f38ee56de663f9fbd8%22%2C%22sender%22%3A%22superxtrapanama.xtra-theme%403.x%22%2C%22provider%22%3A%22vtex.store-graphql%402.x%22%7D%2C%22variables%22%3A%22eyJ0cmVlTGV2ZWwiOjN9%22%7D"]

    domain="https://www.superxtra.com"

    site_code = "SUPERXTRA"
    category_table = "SUPERXTRA_Categories"

    def parse(self, response):
        print(response.url)
        json_data=json.loads(response.text)
        # print(json_data)
        resp_data=json_data['data']['categories']
        for data in resp_data:
            cat_name=data['name']
            cat_url=self.domain+data['href']
            print(cat_name)
            print(cat_url)
            print('-------------------------------')

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )

            # --- LEVEL 2: Sub-Categories Loop ---
            for sub_cat_data in data.get('children', []):
                sub_name = sub_cat_data.get('name') .strip()
                sub_path = sub_cat_data.get('href')
                if not sub_name or not sub_path:
                    continue
                sub_url = self.domain+sub_path

                sub_subcategories_list = []

                # --- LEVEL 3: Sub-Sub Categories / Types Loop ---
                for type_data in sub_cat_data.get('children', []):
                    type_name = type_data.get('name').strip()
                    type_path = type_data.get('href')
                    if not type_name or not type_path:
                        continue
                    type_url =self.domain+type_path

                    # Append to Level 3 list
                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                # Append Level 2 blocks (which now include their compiled Level 3 children)
                category_item['subcategories'].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "subcategories": sub_subcategories_list,
                })

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item