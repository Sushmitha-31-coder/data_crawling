import json
from urllib.parse import urljoin, quote, urlparse
import re
import scrapy

from ..items import CategoryItem

def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

class PetloveCatSpider(scrapy.Spider):
    name = "petlovebr_cat"
    allowed_domains = ["www.petlove.com.br"]
    start_urls = ["https://www.petlove.com.br/"]

    domain = "https://www.petlove.com.br"
    site_code = "PETLOVEBR"
    category_table = "PETLOVEBR_Categories"

    # names for the <li> that has no parent link (Pássaros / Roedores / Peixes)
    group_names = {
        "passaros-livres": "Pássaros",
        "roedores": "Roedores",
        "peixes": "Peixes",
    }

    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,
        # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "a50e118938824ee7bc1fa1fd743357c0",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }



    def parse(self, response):
        # Level 1: top-level <li> under the root <ul>
        for li1 in response.xpath("//ul[@data-v-b1e60e30][not(ancestor::ul)]/li"):
            l1_name = li1.xpath("normalize-space(./a/text())").get()
            l1_url = li1.xpath("./a/@href").get()
            print('------------------cat----------------------------')
            print(l1_name)
            print(l1_url)
            if l1_name is None:
                l1_name=l1_url.split('/')[-1]

            category_item = CategoryItem(
                category_name=l1_name,
                category_url=l1_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            # Level 2
            for li2 in li1.xpath("./ul/li"):
                l2_name = li2.xpath("normalize-space(./a/text())").get()
                l2_url = li2.xpath("./a/@href").get()

                print('-------------sub_cat----------------------')
                print(l2_name)
                print(l2_url)

                # Level 3
                level3 = li2.xpath("./ul/li")
                if not level3:
   
                    continue
                
                sub_subcategories_list = []

                for li3 in level3:
                    level3_name= li3.xpath("normalize-space(./a/text())").get()
                    level3_url = li3.xpath("./a/@href").get()

                    print('---------------type----------------------')
                    print(level3_name)
                    print(level3_url)
                    sub_subcategories_list.append({
                        "category_name": level3_name,
                        "category_url": level3_url,
                        "category_level": 3,
                    })

                category_item["subcategories"].append({
                    "category_name": l2_name,
                    "category_url": l2_url,
                    "category_level": 2,
                    "sub_subcategories": sub_subcategories_list,
                })

            yield category_item