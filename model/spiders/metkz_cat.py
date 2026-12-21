import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem


class MetkzCatSpider(scrapy.Spider):
    name = "metkz_cat"
    allowed_domains = ["www.metro-kz.com"]
    start_urls = ["https://www.metro-kz.com/promo"]

    site_code = "METKZ"
    category_table = "METKZ_Categories"

    def parse(self, response):
        for block in response.xpath("//div[contains(@class,'lvl2Cnt')]"):
            cat_name = block.xpath("normalize-space(.//a[contains(@class,'lvl1Nav')])").get()
            cat_url = block.xpath(".//a[contains(@class,'lvl1Nav')]/@href").get()
            print('CAT:', cat_name, cat_url)
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )

            # direct children only, in menu order
            for ele in block.xpath("./div[contains(@class,'lvl2Ele')]"):

                # A) sub-category with a direct link (no types under it)
                a = ele.xpath(".//a[contains(@class,'lvl2Lbl')]")
                if a:
                    sub_cat_name = a.xpath("normalize-space(text()[1])").get()
                    sub_cat_url = a.xpath("@href").get()
                    print('   SUB:', sub_cat_name, sub_cat_url)


                # B) sub-category that has types (link + types live in lvl3Cnt)
                sid = ele.xpath(".//label[contains(@class,'chld')]/@data-id").get()
                if not sid:
                    continue  # the category's own "all" link (lvl1Nav), skip

                lvl3 = response.xpath(f"//div[@id='nav-{sid}']")
                sub_cat_name = lvl3.xpath("normalize-space(.//a[contains(@class,'lvl2Nav')])").get()
                sub_cat_url = lvl3.xpath(".//a[contains(@class,'lvl2Nav')]/@href").get()
                print('   SUB:', sub_cat_name, sub_cat_url)

                sub_subcategories_list = []
                for t in lvl3.xpath(".//a[contains(@class,'lvl3lbl')]"):
                    type_name = t.xpath("normalize-space(text()[1])").get()
                    type_url = t.xpath("@href").get()
                    print('        TYPE:', type_name, type_url)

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

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
        print('----------------------------------------------------------------------')

