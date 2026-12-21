import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class BoutiqaatCatSpider(scrapy.Spider):
    name = "boutiqaat_cat"
    allowed_domains = ["www.boutiqaat.com"]
    start_urls = ["https://www.boutiqaat.com/en-kw/women/","https://www.boutiqaat.com/en-kw/men/"]

    site_code = "BOUTIQAAT"
    category_table = "BOUTIQAAT_Categories"

    def parse(self, response):
        print(response.url)
        script_data=response.xpath('.//script[@id="__NEXT_DATA__"]/text()').get()
        # print(script_data)
        json_data=json.loads(script_data)
        props=json_data['props']['pageProps']['I_AM_FROM_SERVER']['dataAssets']['categories']['shoplanding_category']
        for prd_data in props:
            cat_name=prd_data['name']
            cat_url=prd_data['category_url']
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )

            sub_cat_data =prd_data['children']
            for sub_data in sub_cat_data:
                sub_cat_name=sub_data['name']
                sub_cat_url=sub_data['category_url']

                # print(sub_cat_name)
                # print(sub_cat_url)
                # print('======================================================')
                
                sub_subcategories_list = []
                if 'children' in sub_data:
                    type_data=sub_data['children']
                    for ty_data in type_data:
                        type_name=ty_data['name']
                        type_url=ty_data['category_url']
                        print(type_name)
                        print(type_url)
                        print('=========================================')

                        sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                        })

                category_item['subcategories'].append({
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    "subcategories": sub_subcategories_list,
                })
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")

            # print(subcategories)
            yield category_item
                    
            print('-----------------------------------------------------------------------------------')


