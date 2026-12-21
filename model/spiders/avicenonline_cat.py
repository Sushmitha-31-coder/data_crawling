import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem
import re
import scrapy

class AvicenonlineCatSpider(scrapy.Spider):
    name = "avicenonline_cat"
    allowed_domains = ["www.avicenonline.com"]
    start_urls = ["https://www.avicenonline.com"]

    site_code = "AVICENONLINE"
    category_table = "AVICENONLINE_Categories"

    domain="https://www.avicenonline.com"
    def parse(self, response):
        print(response.url)
        resps_data=response.xpath('.//li[@class="avm-cat"]')
        for prd_data in resps_data:
            cat_name=prd_data.xpath('.//summary[@class="avm-row"]/span/text()').get()
            print(cat_name)
            cat_url=self.domain+prd_data.xpath('.//a/@href').get()
            if cat_name is None:
                cat_url=''
            
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            print(cat_url)
            print('-----------------------------------')
            sub_cat_data=prd_data.xpath('.//details[@class="avm-acc avm-acc--l2"]')
            for sub_data in sub_cat_data:
                sub_cat_name=sub_data.xpath('.//summary[@class="avm-row avm-row--l2"]/span/text()').get()
                print(sub_cat_name)
                sub_cat_url=self.domain+sub_data.xpath('.//a/@href').get()
                print(sub_cat_url)

                types_list = []
                type_data=sub_data.xpath('.//a[@class="avm-chip"]')
                for ty_data in type_data:
                    type_name=ty_data.xpath('.//text()').get()
                    type_url=self.domain+ty_data.xpath('.//@href').get()
                    print(type_name)
                    print(type_url)
                    types_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                category_item['subcategories'].append({
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    "subcategories": types_list,
                })

            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
            print('------------------------------------------------------------------------------')
        
            