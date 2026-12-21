import scrapy
from urllib.parse import urljoin
from ..items import CategoryItem


class A220lvCatSpider(scrapy.Spider):
    name = "220lv_cat"
    allowed_domains = ["220.lv"]
    start_urls = ["https://220.lv/lv/katalogs"]

    site_code = "LV220"
    category_table = "LV220_Categories"

    def parse(self, response):
        for cat_data in response.xpath('.//div[@class="c-categories-list__item"]'):
            cat_url = cat_data.xpath('.//a/@href').get()
            cat_name = (cat_data.xpath('.//h2/text()').get() or "").strip()

            item = CategoryItem(
                category_name=cat_name,
                category_url=response.urljoin(cat_url),
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            # level 2 entries for this top category
            subs = []
            for sub_data in cat_data.xpath(
                './/div[@class="c-categories-list__subcategories"]//a'
            ):
                sub_url = sub_data.xpath('./@href').get()
                sub_name = (sub_data.xpath('.//span/text()').get() or "").strip()
                if not sub_url:
                    continue
                subs.append({
                    "category_name": sub_name,
                    "category_url": response.urljoin(sub_url),
                    "category_level": 2,
                    "sub_subcategories": [],
                })

            if not subs:
                yield item
                continue

            # chain requests: fetch each level-2 page, then yield the item at the end
            yield scrapy.Request(
                url=subs[0]["category_url"],
                callback=self.parse_sub_sub_categories,
                cb_kwargs={"item": item, "subs": subs, "idx": 0},
                dont_filter=True,
            )

    def parse_sub_sub_categories(self, response, item, subs, idx):
        sub = subs[idx]

        # level 3 (types) + level 4 (sub types)
        for ty_data in response.xpath(
            './/ul[@class="menu link-menu link-menu__has-submenu filters-group"]'
            '//li[@widget="Filter"]'
        ):
            type_url = ty_data.xpath('.//a/@href').get()
            type_name = (ty_data.xpath('.//a/text()').get() or "").strip()
            if not type_url:
                continue

            sub_types = []
            for sub_ty in ty_data.xpath('.//ul[@class="menu link-menu filters-block-list"]//a'):
                st_url = sub_ty.xpath('./@href').get()
                st_name = (sub_ty.xpath('.//text()').get() or "").strip()
                if not st_url:
                    continue
                sub_types.append({
                    "category_name": st_name,
                    "category_url": response.urljoin(st_url),
                    "category_level": 4,
                })

            sub["sub_subcategories"].append({
                "category_name": type_name,
                "category_url": response.urljoin(type_url),
                "category_level": 3,
                "sub_sub_subcategories": sub_types,
            })

        item["subcategories"].append(sub)

        # next level-2 page, or finish and yield the item
        if idx + 1 < len(subs):
            yield scrapy.Request(
                url=subs[idx + 1]["category_url"],
                callback=self.parse_sub_sub_categories,
                cb_kwargs={"item": item, "subs": subs, "idx": idx + 1},
                dont_filter=True,
            )
        else:
            yield item