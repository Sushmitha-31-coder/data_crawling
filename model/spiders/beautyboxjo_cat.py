import itertools
import json
import re
from urllib.parse import urljoin

import scrapy

from ..items import CategoryItem


class BeautyboxjoCatSpider(scrapy.Spider):
    name = "beautyboxjo_cat"
    allowed_domains = ["beautyboxjo.com"]

    BASE_URL = "https://beautyboxjo.com/"

    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        },
        "DOWNLOAD_DELAY": 0.5,
        "CONCURRENT_ITEMS": 1,  # keeps items reaching the pipeline in menu order
    }


    site_code = "BEAUTYBOXJO"
    category_table = "BEAUTYBOXJO_Categories"
    start_urls = ["https://beautyboxjo.com"]

    AMBIGUOUS_SLUGS = {"concern", "product-type"}

    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        },
        "DOWNLOAD_DELAY": 0.5,
        "CONCURRENT_ITEMS": 1,  # keeps items reaching the pipeline in menu order
    }

    # ---------- helpers ----------
    @staticmethod
    def _text(sel):
        """Clean text of an <a> or <summary> (removes newlines / extra spaces, ignores svg)."""
        txt = sel.xpath("string(.)").get()
        return " ".join(txt.split()) if txt else None

    @staticmethod
    def _slugify(text):
        text = (text or "").lower().replace("&", " ")
        return re.sub(r"[^a-z0-9]+", "-", text).strip("-")

    def _url(self, a_sel):
        href = a_sel.xpath("./@href").get() if a_sel else None
        return urljoin(self.BASE_URL, href) if href else None

    def _build_url(self, slug):
        return urljoin(self.BASE_URL, f"collections/{slug}") if slug else None

    def _node(self, li):
        """Return (name, url, slug) for any <li>: plain link or <details><summary> toggle."""
        a = li.xpath("./a")
        if a:
            name = self._text(a[0])
            url = self._url(a[0])
            slug = self._slugify(name)
            if not url:                                  # <a> without href
                url = self._build_url(slug)
            return name, url, slug

        summary = li.xpath("./details/summary")
        if summary:
            name = self._text(summary[0])
            aria = summary[0].xpath("./@aria-controls").get() or ""
            slug = re.sub(r"^(child)?link-", "", aria) or self._slugify(name)
            return name, None, slug                      # url is built by the caller

        return None, None, None

    # ---------- spider ----------
    async def start(self):
        yield scrapy.Request(self.BASE_URL, callback=self.parse)

    def parse(self, response):
        print(response.url)

        # ONLY the first drawer menu on the page (the (...)[1] part)
        top_lis = response.xpath(
            '(//ul[contains(@class,"menu-drawer__menu") and contains(@class,"has-submenu")])[1]/li'
        )
        print(f"TOP LEVEL CATEGORIES FOUND: {len(top_lis)}")   # should print 12

        seen = set()   # skip repeated top-level names

        for cat_li in top_lis:
            # ---------- LEVEL 1 ----------
            cat_name, cat_url, cat_slug = self._node(cat_li)
            if not cat_name or cat_name.lower() in seen:
                continue
            seen.add(cat_name.lower())
            if not cat_url:
                cat_url = self._build_url(cat_slug)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[],
            )

            # ---------- LEVEL 2 ----------
            sub_lis = cat_li.xpath(
                './details/div[contains(@class,"menu-drawer__submenu")]'
                '/div[contains(@class,"menu-drawer__inner-submenu")]/ul/li'
            )
            for sub_li in sub_lis:
                sub_name, sub_url, sub_slug = self._node(sub_li)
                if not sub_name:
                    continue
                if not sub_url:
                    if sub_slug in self.AMBIGUOUS_SLUGS:
                        sub_slug = f"{cat_slug}-{sub_slug}"
                    sub_url = self._build_url(sub_slug)

                # ---------- LEVEL 3 ----------
                types = []
                for type_a in sub_li.xpath(
                    './details/div[contains(@class,"menu-drawer__submenu")]/ul/li/a'
                ):
                    type_name = self._text(type_a)
                    if not type_name:
                        continue
                    type_url = self._url(type_a) or self._build_url(self._slugify(type_name))
                    types.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                category_item["subcategories"].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "sub_subcategories": types,   # key your pipeline reads
                })

            sub_count = len(category_item["subcategories"])
            type_count = sum(len(s["sub_subcategories"]) for s in category_item["subcategories"])
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']} "
                  f"({sub_count} subcats, {type_count} types)")
            yield category_item