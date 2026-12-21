import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem
import re
import scrapy


class TajclassCatSpider(scrapy.Spider):
    name = "tajclass_cat"
    allowed_domains = ["tajclass.com"]
    start_urls = ["https://tajclass.com"]
    category_url_pattern = "/collections/"

    domain = "https://tajclass.com"
    skip_categories = {"shop by brand"} 

    site_code = "TAJJO"
    category_table = "TAJJO_Categories"

    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "FEED_EXPORT_ENCODING": "utf-8",
        "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    }

    def parse(self, response):
        def clean(text):
            return " ".join((text or "").split())

        def slug_url(name):
            # group headers have no href -> build it like domain + pattern + slug
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", " ")).strip("-")
            return self.domain + self.category_url_pattern + slug if slug else ""

        def link_url(href):
            if not href or href.strip() in ("", "#"):
                return ""
            return urljoin(self.domain + "/", href)

        # STEP 1: level 1 -> top level menu items
        categories = response.xpath(
            '//div[contains(@class,"menu-drawer__menus")]'
            '/ul[contains(@class,"flex-grow")]/li[contains(@class,"menu-drawer__item")]'
        )

        for cat in categories:
            details = cat.xpath('./details[@level="top"]')

            if details:
                cat_name = clean(details.xpath(
                    './summary//span[contains(@class,"flex")]').xpath('string(.)').get())
                if cat_name.lower() in self.skip_categories:
                    continue
                cat_url = slug_url(cat_name)
                sub_nodes = details.xpath('./div[contains(@class,"menu-drawer__submenu")]/ul/li')
            else:                                          # plain link e.g. Bazar
                a = cat.xpath('./a')
                cat_name = clean(a.xpath('string(.)').get())
                cat_url = link_url(a.xpath('@href').get())
                sub_nodes = []

            print('------------------cat data-------------------------')
            print(cat_name)
            print(cat_url)
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            # STEP 2: level 2 -> sub categories
            for sub in sub_nodes:
                acc = sub.xpath('./details')

                if acc:
                    sub_name = clean(acc.xpath('./summary/span[1]').xpath('string(.)').get())
                    sub_url = slug_url(sub_name)
                    type_nodes = acc.xpath('.//ul//li//a[@href]')
                else:                                      # direct link e.g. NDR
                    a = sub.xpath('./a')
                    sub_name = clean(a.xpath('string(.)').get())
                    sub_url = link_url(a.xpath('@href').get())
                    type_nodes = []

                print('------------sub cat data----------------------------')
                print(sub_name)
                print(sub_url)

                # STEP 3: level 3 -> types
                types_list = []
                for t in type_nodes:
                    type_name = clean(t.xpath('string(.)').get())
                    type_url = link_url(t.xpath('@href').get())
                    if type_url is None:
                        type_url = slug_url(type_name)
                    print('------------type data------------------------')
                    print(type_name)
                    print(type_url)
                    types_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                category_item['subcategories'].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "subcategories": types_list,
                })

            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
            print('------------------------------------------------------------------------------')