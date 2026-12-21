import json
from urllib.parse import urljoin, quote
import re
import scrapy

from ..items import CategoryItem

def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

class JumiaghCatSpider(scrapy.Spider):
    name = "jumiagh_cat"
    allowed_domains = ["www.jumia.com.gh"]
    start_urls = ["https://www.jumia.com.gh/fragment/fly-out/?lang=en"]

    domain = "https://www.jumia.com.gh"
    site_code = "JUMIAGH"
    category_table = "JUMIAGH_Categories"

    def build_url(self, response, href, name):
        href = (href or "").strip()
        if href:
            return response.urljoin(href)          # relative -> absolute
        return response.urljoin(f"/{slugify(name)}/")

    def parse(self, response):
        cats = response.xpath(
            '//div[@class="flyout"]/*[self::a or self::span]'
            '[contains(concat(" ", normalize-space(@class), " "), " itm ")]'
        )
        for cat in cats:
            cat_name = cat.xpath('normalize-space(./span[@class="text"])').get()
            cat_url = self.build_url(response, cat.xpath('./@href').get(), cat_name)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            sub = cat.xpath('./following-sibling::*[1][self::div and contains(@class,"sub")]')

            for block in sub.xpath('.//div[@class="cat"]'):
                tit = block.xpath('./*[contains(@class,"tit")]')
                sub_name = tit.xpath('normalize-space(.)').get()
                sub_url = self.build_url(response, tit.xpath('./@href').get(), sub_name)

                sub_subcategories_list = []
                # a OR span, so items without a link are included too
                for t in block.xpath('./*[contains(@class,"s-itm")]'):
                    type_name = t.xpath('normalize-space(.)').get()
                    if not type_name or type_name == "New Link":   # skip empty / placeholder items
                        continue
                    type_url = self.build_url(response, t.xpath('./@href').get(), type_name)
                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                category_item["subcategories"].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "sub_subcategories": sub_subcategories_list,
                })

            yield category_item