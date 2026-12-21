import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem


class MojaCatSpider(scrapy.Spider):
    name = "moja_cat"
    allowed_domains = ["www.moja-lekarna.com"]
    start_urls = ["https://www.moja-lekarna.com"]

    site_code = "MOJA"
    category_table = "MOJA_Categories"

    domain="https://www.moja-lekarna.com"
    def parse(self, response):
        print(response.url)
        reps_data=response.xpath('.//ul[@class="top-menu notmobile"]//li')
        for cat_data in reps_data:
            cat_url=self.domain+cat_data.xpath('.//a/@href').get()
            cat_name=cat_data.xpath('.//a/text()').get().strip()
            print(cat_name)
            print(cat_url)
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )


            sub_cat_data=cat_data.xpath('.//ul[@class="sublist first-level"]//li')
            for sub_data in sub_cat_data:
                sub_cat_url=self.domain+sub_data.xpath('.//a/@href').get()
                sub_cat_name=sub_data.xpath('.//a/text()').get().strip()
                print(sub_cat_name)
                print(sub_cat_url)

                sub_subcategories_list = []
                type_data=sub_data.xpath('.//ul[@class="sublist "]//li')
                for ty_data in type_data:
                    type_url=self.domain+ty_data.xpath('.//a/@href').get()
                    type_name=ty_data.xpath('.//a/text()').get().strip()
                    print(type_name)
                    print(type_url)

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
            yield category_item
            print('------------------------------------------------------------------------------')
                    
            print('-----------------------------------------------------------------------------------')

