import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class LijepaCatSpider(scrapy.Spider):
    name = "lijepa_cat"
    allowed_domains = ["www.lijepa.hr"]
    start_urls = ["https://www.lijepa.hr"]

    domain="https://www.lijepa.hr"
    site_code = "LIJEPA"
    category_table = "LIJEPA_Categories"

    def parse(self, response):
        resps_data=response.xpath('.//div[@class="container header-bottom"]//li[starts-with(@class, "nav-item nav-item-")]')
        # print(resps_data)
        for url_data in resps_data:
            cat_url='https://www.lijepa.hr'+url_data.xpath('.//a/@href').get()
            print(cat_url)
            cat_name=url_data.xpath('.//a/text()').get().strip()
            print(cat_name)
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )

            sub_cat_data=url_data.xpath('.//ul[@class="level-1"]//li[@class="nav-item"]')
            for sub_data in sub_cat_data:
                sub_cat_url='https://www.lijepa.hr'+sub_data.xpath('.//a/@href').get()
                print(sub_cat_url)
                sub_cat_name=sub_data.xpath('.//a/text()').get().strip()
                print(sub_cat_name)

                category_item['subcategories'].append({
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    # "subcategories": sub_subcategories_list,
                })
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
            print('====================================================================')