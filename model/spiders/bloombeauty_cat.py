import re
from urllib.parse import quote

import scrapy

from ..items import CategoryItem


class BloombeautyCatSpider(scrapy.Spider):
    name = "bloombeauty_cat"
    allowed_domains = ["bloombeauty.uz"]
    start_urls = ["https://bloombeauty.uz/en/"]

    site_code = "BLOOMBEAUTY"
    category_table = "BLOOMBEAUTY_Categories"  # change to your real table name

    def parse(self, response, category_item=None):
        # ------------------------------------------------------------------
        # 1) HOME PAGE: top-level categories
        # ------------------------------------------------------------------
        if category_item is None:
            seen = set()
            for a in response.xpath(
                '//a[contains(@href,"/en/catalog/") and contains(normalize-space(.),"›")]'
            ):
                cat_name = a.xpath("normalize-space(.)").get().replace("›", "").strip()
                href = a.xpath("./@href").get()
                if not cat_name or not href:
                    continue

                cat_url = response.urljoin(href)
                if cat_url in seen:
                    continue
                seen.add(cat_url)

                item = CategoryItem(
                    category_name=cat_name,
                    category_url=cat_url,
                    parent_id=1,
                    category_table=self.category_table,
                    category_level=1,
                    subcategories=[],
                )
                yield response.follow(
                    cat_url,
                    callback=self.parse,
                    cb_kwargs={"category_item": item},
                    errback=self.on_error,
                    meta={"item": item},
                )
            return

        # ------------------------------------------------------------------
        # 2) CATEGORY PAGE: sub-categories (checkbox filter list)
        # ------------------------------------------------------------------
        checkboxes = response.xpath(
            '//ul[contains(@class,"es-child-cats-list")]//input[@type="checkbox"]'
        )
        seen_sub = set()

        for cb in checkboxes:
            value = (cb.xpath("./@value").get() or "").strip()

            # Name = text of the nearest <li>, ignoring any nested <ul>
            texts = cb.xpath(
                "./ancestor::li[1]/node()[not(self::ul)]//text() | ./ancestor::li[1]/text()"
            ).getall()
            sub_cat_name = " ".join(t.strip() for t in texts if t.strip())
            sub_cat_name = re.sub(r"\s*\d+$", "", sub_cat_name).strip()  # drop trailing count

            self.logger.info("RAW sub: name=%r value=%r", sub_cat_name, value)

            if not sub_cat_name or not value:
                continue

            # value is the filter id (uuid) -> build the site's filtered-catalog URL
            base_url = category_item["category_url"].split("?")[0]
            sub_cat_url = (
                f"{base_url}?page=1&brands=%5B%5D&price_from=&price_to=&sort="
                f"&categories=%5B%5D&filterUrls=%5B%22{quote(value)}%22%5D"
                f"&discountPercent=%5B%5D"
            )

            if sub_cat_url in seen_sub:
                continue
            seen_sub.add(sub_cat_url)

            category_item["subcategories"].append(
                {
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    "subcategories": [],  # site shows only 2 levels
                }
            )

        print(
            f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']} "
            f"({len(category_item['subcategories'])} sub-categories)"
        )
        yield category_item

    def on_error(self, failure):
        # If a category page fails, still send the top-level item so it isn't lost
        item = failure.request.meta.get("item")
        self.logger.error("Failed %s: %s", failure.request.url, failure.value)
        if item is not None:
            yield item