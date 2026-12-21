import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class ArazCatSpider(scrapy.Spider):
    name = "araz_cat"
    allowed_domains = ["www.arazmarket.az"]
    category_url_pattern = "/az/categories/"
    start_urls = ["https://www.arazmarket.az/az"]
    domain="https://www.arazmarket.az"
    category_url_pattern = "/collections"

    site_code = "SHPBN"
    category_table = "SHPBN_Categories"

    def parse(self, response):
        # STEP 1: XPath to get the Next.js script tags
        script = response.xpath(
            '//script[contains(text(), \'self.__next_f.push([1,"18:\')]/text()'
        ).get()
        # print(script)

        m = re.search(r'self\.__next_f\.push\(\[1,"(.*)"\]\)', script, re.S)
        payload = json.loads('"' + m.group(1) + '"')
        # payload now looks like: 18:[["$","$L1a",null,{"data":[{"id":65,...

        # STEP 3: cut from "data": and decode the list
        start = payload.find('"data":')
        categories, _ = json.JSONDecoder().raw_decode(payload[start + len('"data":'):])

        # STEP 4: level 1 (K1)
        for cat in categories:
            cat_name = cat.get("title", "")
            cat_url = self.domain + self.category_url_pattern + cat.get("slug", "")
            print('------------------cat data-------------------------')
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


            # STEP 5: level 2 (K2)
            for sub in cat.get("sub", []):
                sub_name = sub.get("title", "")
                sub_url = self.domain + self.category_url_pattern + sub.get("slug", "")
                print('------------sub cat data----------------------------')
                print(sub_name)
                print(sub_url)

                sub_subcategories_list = []
                # STEP 6: level 3 (K3)
                for sub2 in sub.get("sub", []):
                    sub2_name = sub2.get("title", "")
                    sub2_url = self.domain + self.category_url_pattern + sub2.get("slug", "")
                    print('------------sub sub cat data------------------------')
                    print(sub2_name)
                    print(sub2_url)
                    sub_subcategories_list.append({
                        "category_name": sub2_name,
                        "category_url": sub2_url,
                        "category_level": 3,
                        })

                    sub_type_categories_list = []
                    # STEP 7: level 4 (K4)
                    for sub3 in sub2.get("sub", []):
                        sub3_name = sub3.get("title", "")
                        sub3_url = self.domain + self.category_url_pattern + sub3.get("slug", "")
                        print('------------sub sub sub cat data--------------------')
                        print(sub3_name)
                        print(sub3_url)
                        sub_type_categories_list.append({
                        "category_name": sub3_name,
                        "category_url": sub3_url,
                        "category_level": 4,
                        })
        
                category_item['subcategories'].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "subcategories": sub_subcategories_list,
                })
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
            print('------------------------------------------------------------------------------')
                    