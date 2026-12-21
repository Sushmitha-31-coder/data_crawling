import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem


class AquaelzooplcatSpider(scrapy.Spider):
    name = "aquaelzooplcat"
    allowed_domains = ["www.aquaelzoo.pl"]
    start_urls = ["https://www.aquaelzoo.pl"]

    site_code = "AQLPL"
    category_table = "AQLPL_Categories"

    def parse(self, response):
        resp_data=response.xpath('.//ul[@class="jxmegamenu clearfix top-level-menu jxmegamenu_item"]//li[contains(@class,"top-level-menu-li jxmegamenu_item it")]')
        for cat_li in resp_data:
            # print(cat_li)
            # 1. Fetch main category text and URL
            # We use normalize-space() to clean up extra whitespaces/newlines in the HTML
            cat_text = cat_li.xpath('.//img/@alt').get()
            # cat_text = cat_li.xpath('.//a[contains(@class, "top-level-menu-li-a")]/text()').get()
            if cat_text is None:
                cat_text = cat_li.xpath('.//a[contains(@class, "top-level-menu-li-a")]/text()').get()
            cat_text=cat_text.strip()
            cat_url = cat_li.xpath('.//a[contains(@class, "top-level-menu-li-a")]/@href').get()
            # print( cat_text)
            # print('cat_url', cat_url)

            category_item = CategoryItem(
                    category_name=cat_text,
                    category_url=cat_url,
                    parent_id=1,
                    category_table=self.category_table,
                    category_level=1,
                    subcategories=[]
                )

            # print('---------------------------------------------------------')
            # 2. Loop through all subcategories inside this specific main category
            for sub_li in cat_li.xpath('.//ul[@class="content"]/li[contains(@class, "category")]'):
                sub_cat_name = sub_li.xpath('.//a/@title').get()
                if sub_cat_name is None:
                    sub_cat_name = sub_li.xpath('.//a/text()').get()
                sub_cat_url = sub_li.xpath('.//a/@href').get()
                print('sub_cat_name', sub_cat_name)
                print('sub_cat_url',sub_cat_url)
            # print('---------------------------------------------------------')

                category_item['subcategories'].append({
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    "subcategories": [],
                })
            
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item