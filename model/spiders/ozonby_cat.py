import json
import scrapy

from ..items import CategoryItem


class OzonbyCatSpider(scrapy.Spider):
    name = "ozonby_cat"
    allowed_domains = ["ozon.by"]
    start_urls = ["https://ozon.by"]

    site_code = "OZONBY"
    category_table = "OZONBY_Categories"

    # api = ("https://ozon.kz/api/composer-api.bx/_action/v2/"
    #        "categoryChildV3?menuId=185&categoryId={cid}&hash=")
    # https://ozon.by/api/composer-api.bx/_action/v2/categoryChildV3?menuId=185&categoryId=9000&hash=


    api=("https://ozon.by/api/composer-api.bx/_action/v2/categoryChildV3?menuId=185&categoryId={cid}&hash=")

    # top-level categoryIds seen in the Network tab
    top_ids = [
        15500, 7500, 17777, 7000, 6500, 10500, 11000, 9700, 9200, 6000,
        12300, 16500, 13500, 15000, 9000, 13100, 14572, 8000, 18000,
        13300, 7697, 50001, 33332,
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

    # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    domain='https://ozon.by'
    def full_url(self, node):
        link = node.get("url") or ""
        return link if link.startswith("http") else self.domain + link
 
    async def start(self):
        for cid in self.top_ids:
            yield scrapy.Request(self.api.format(cid=cid), callback=self.parse,
                                 cb_kwargs={"cid": cid})
 
    def parse(self, response, cid):
        data = json.loads(response.text).get("data") or {}
 
        # level 1: top category  (data.title / data.url)
        item = CategoryItem(
            category_name=data.get("title"),
            category_url=self.full_url(data),
            parent_id=1,
            category_table=self.category_table,
            category_level=1,
            subcategories=[],
        )
 
        # data.columns[].categories[]  -> level 2
        for column in data.get("columns", []):
            for sub in column.get("categories", []):
                # sub.categories[] -> level 3 (types)
                types = [{
                    "category_name": ty.get("title"),
                    "category_url": self.full_url(ty),
                    "category_level": 3,
                    "sub_sub_subcategories": [],
                } for ty in sub.get("categories", [])]
 
                item["subcategories"].append({
                    "category_name": sub.get("title"),
                    "category_url": self.full_url(sub),
                    "category_level": 2,
                    "sub_subcategories": types,
                })
 
        yield item