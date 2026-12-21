import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class TtmusacatSpider(scrapy.Spider):
    name = "ttmusacat"
    allowed_domains = ["www.tomthumb.com"]
    start_urls = ["https://www.tomthumb.com"]

    site_code = "TTMUSA"
    category_table = "TTMUSA_Categories"

    domain="https://www.tomthumb.com"
    def parse(self, response):
        print(response.url)
        # 1. Target the common wrapper element holding a category and its children
        # Adjust '//div[@class="menu-wrapper"]' to match your actual HTML container tag
        resp_data=response.xpath('//div[@class="t_nav__primary"]//li[@class="level1 t_nav__categories_item"]')
        # print(resp_data.extract())
        for data in resp_data:
            # print(data) 
            print('--------------------------------------------------------------------------') 
            
            categories = data.xpath('.//li[@class="t_nav__dd__item t_nav__dd__item-pad nav-item"]')
    
            for cat in categories:
                # Extract name and URL relative to the category element node
                # Using normalized-space() removes the messy \n and space artifacts from the text
                category_name = cat.xpath('.//a/text()').get().strip()
                category_url = self.domain +cat.xpath('.//a/@href').get()
                
                print(f"Category: {category_name}")
                print(f"URL: {category_url}")

                category_item = CategoryItem(
                    category_name=category_name,
                    category_url=category_url,
                    parent_id=1,
                    category_table=self.category_table,
                    category_level=1,
                    subcategories=[]
                )
        
        
            sub_categories = data.xpath('.//li[@class="t_nav__dd__item t_nav__dd__item-child  nav-item"]')

            for sub_cat in sub_categories:
                # Extract name and URL relative to the category element node
                # Using normalized-space() removes the messy \n and space artifacts from the text
                sub_category_name = sub_cat.xpath('.//a/text()').get().strip()
                sub_category_url = self.domain+sub_cat.xpath('.//a/@href').get()
                
                print(f"sub_Category: {sub_category_name}")
                print(f"sub_URL: {sub_category_url}")

                category_item['subcategories'].append({
                    "category_name": sub_category_name,
                    "category_url": sub_category_url,
                    "category_level": 2,
                    "subcategories": [],
                })

            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item