import scrapy
from ..items import CategoryItem


class SanroqueCatSpider(scrapy.Spider):
    name = "sanroque_cat"
    allowed_domains = ["www.sanroque.com.uy"]
    start_urls = ["https://www.sanroque.com.uy/"]

    site_code = "SANROQUE"
    category_table = "SANROQUE_Categories"

    def parse(self, response):
        categories = response.xpath('//ul[@id="footerCategorias"]/li')

        for cat in categories:
            cat_name = cat.xpath('normalize-space(./a[@class="tit"])').get()
            cat_href = cat.xpath('./a[@class="tit"]/@href').get()
            if not cat_name or not cat_href:
                continue
            cat_url = response.urljoin(cat_href)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            # --- LEVEL 2: Sub-categories ---
            for sub in cat.xpath('./div[@class="subMenu"]//li/a'):
                sub_name = sub.xpath("normalize-space(.)").get()
                sub_href = sub.xpath("@href").get()
                if not sub_name or not sub_href:
                    continue

                category_item["subcategories"].append({
                    "category_name": sub_name,
                    "category_url": response.urljoin(sub_href),
                    "category_level": 2,
                    "subcategories": [],
                })

            self.logger.info(
                "%s -> %d subcategories",
                cat_name, len(category_item["subcategories"]),
            )
            yield category_item