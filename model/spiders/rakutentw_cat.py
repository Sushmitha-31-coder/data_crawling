import scrapy

from ..items import CategoryItem


class RakutenTwCategoryPageSpider(scrapy.Spider):
    name = "rakutentw_cat"
    allowed_domains = ["www.rakuten.com.tw"]
    start_urls = ["https://www.rakuten.com.tw/category/"]

    site_code = "RAKUTENTW"
    category_table = "RAKUTENTW_Categories"

    # custom_settings = {
    #     "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    #                   "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    # }

    # ---- UNVERIFIED selectors: adjust after checking the log counts ----
    L1_BLOCKS = '//*[starts-with(@id, "ui-store-n")]'            # one block per top category
    L1_LINK   = '(.//h2//a[contains(@href,"/category/")])[1]'    # first heading link in block
    L2_GROUPS = './/h3[.//a[contains(@href,"/category/")]]'      # one heading per sub category
    L3_LINKS  = './following-sibling::*[1]//a[contains(@href,"/category/")]'   # items after it
    # --------------------------------------------------------------------

    def parse(self, response):
        blocks = response.xpath(self.L1_BLOCKS)
        n2 = n3 = 0
        seen = set()

        for blk in blocks:
            l1 = blk.xpath(self.L1_LINK)
            cat_name = l1.xpath("normalize-space(.)").get()
            cat_url = response.urljoin(l1.xpath("./@href").get() or "")
            if not cat_name or cat_url in seen:
                continue
            seen.add(cat_url)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            for g in blk.xpath(self.L2_GROUPS):
                a = g.xpath('.//a[contains(@href,"/category/")][1]')
                sub_name = a.xpath("normalize-space(.)").get()
                sub_url = response.urljoin(a.xpath("./@href").get() or "")
                if not sub_name:
                    continue

                sub_subcategories_list = []
                for t in g.xpath(self.L3_LINKS):
                    type_name = t.xpath("normalize-space(.)").get()
                    if not type_name:
                        continue
                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": response.urljoin(t.xpath("./@href").get() or ""),
                        "category_level": 3,
                    })
                n3 += len(sub_subcategories_list)
                n2 += 1

                category_item["subcategories"].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "sub_subcategories": sub_subcategories_list,
                })

            yield category_item

        self.logger.info("blocks=%d level1=%d level2=%d level3=%d",
                         len(blocks), len(seen), n2, n3)