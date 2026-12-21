import re
import unicodedata

import scrapy
from ..items import CategoryItem


class DevotoCatSpider(scrapy.Spider):
    name = "devoto_cat"
    allowed_domains = ["www.devoto.com.uy", "devoto.com.uy"]
    domine = "https://www.devoto.com.uy"

    site_code = "DEVOTO"
    category_table = "DEVOTO_Categories"

    # Level 1 = Departamento    /products/category/almacen/10
    # Level 2 = Categoría       /products/category/canasta-familiar/1010
    # Level 3 = Sub-categoría   /products/category/aceites/101011
    #
    # Ids are hierarchical (parent id + 2 digits) and the url slug is ignored, so
    # children are found by requesting parent_id + 01..99 one after another and
    # keeping the pages that exist (an unknown id shows the title "x").
    # department ids from the site menu (ALMACÉN=10 ... OTRAS CATEGORÍAS=91)
    department_ids = [10, 11, 12, 14, 15, 20, 21, 22, 23, 30, 31, 32, 33, 40, 41, 42, 43, 91]

    # ------------------------------------------------------------------ helpers
    def clean(self, text):
        return re.sub(r"\s+", " ", text or "").strip()

    def slugify(self, text):
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

    def page_name(self, response):
        title = response.xpath("//title/text()").get(default="")
        m = re.match(r"\s*Resultados de categor[ií]a:\s*(.*?)\s*(?:\|.*)?$", title)
        return self.clean(m.group(1)) if m else ""

    def facet(self, response, label):
        """Values listed under a filter heading (CATEGORÍA / SUB-CATEGORÍA)."""
        xp = (f"//h6[normalize-space()='{label}']/following-sibling::*"
              f"[preceding-sibling::h6[1][normalize-space()='{label}']]//text()")
        texts = response.xpath(xp).getall()
        if not texts:
            xp = (f"//h6[normalize-space()='{label}']/following-sibling::text()"
                  f"[preceding-sibling::h6[1][normalize-space()='{label}']]")
            texts = response.xpath(xp).getall()
        values = []
        for t in texts:
            v = self.clean(t)
            if v and v != "No Usar" and v not in values:
                values.append(v)
        return values

    def read_node(self, response, cat_id):
        """Return (name, url, sub_expected) if this id is a real category page, else None."""
        name = self.page_name(response)
        if not name or name == "x" or "No se encontraron productos" in response.text:
            return None
        return {
            "name": name,
            "url": f"{self.domine}/products/category/{self.slugify(name)}/{cat_id}",
            "id": cat_id,
            "sub_expected": len(self.facet(response, "SUB-CATEGORÍA")),
        }

    def probe_request(self, parent_id, n, callback, errback, meta):
        meta = dict(meta, n=n)
        return scrapy.Request(
            url=f"{self.domine}/products/category/x/{parent_id}{n:02d}",
            callback=callback,
            errback=errback,
            meta=meta,
            dont_filter=True,
        )

    # ------------------------------------------------------- LEVEL 1: departments
    def start_requests(self):
        print()
        print("############################################")
        print("DEVOTO CATEGORY SPIDER")
        print("############################################")
        for dept_id in self.department_ids:
            yield scrapy.Request(
                url=f"{self.domine}/products/category/x/{dept_id}",
                callback=self.parse,
                errback=self.parse_failed,
                meta={"dept_id": str(dept_id)},
                dont_filter=True,
            )

    def parse_failed(self, failure):
        print("REQUEST FAILED:", failure.request.url, repr(failure.value), flush=True)

    def parse(self, response):
        dept_id = response.meta["dept_id"]
        main_name = self.page_name(response)
        main_url = f"{self.domine}/products/category/{self.slugify(main_name)}/{dept_id}"

        print()
        print("============================================")
        print("MAIN CATEGORY")
        print("============================================")
        print("STATUS:", response.status)
        print("NAME:", main_name)
        print("URL:", main_url)
        print("PARENT ID: 1", flush=True)

        category_item = CategoryItem(
            category_name=main_name,
            category_url=main_url,
            parent_id=1,
            category_table=self.category_table,
            category_level=1,
            subcategories=[]  # populated via downstream callbacks
        )

        expected = len(self.facet(response, "CATEGORÍA"))
        print("EXPECTED CATEGORIES:", expected, flush=True)
        if not main_name or main_name == "x" or expected == 0:
            print(f"NO CATEGORIES FOUND FOR: {main_name}")
            yield category_item
            return

        # ---- LEVEL 2: probe dept_id + 01..99 ----
        meta = {"item": category_item, "parent_id": dept_id, "expected": expected, "cats": []}
        yield self.probe_request(dept_id, 1, self.parse_sub_categories,
                                 self.sub_categories_failed, meta)

    # ------------------------------------------------------ LEVEL 2: categories
    def parse_sub_categories(self, response):
        node = self.read_node(response, response.meta["parent_id"] + f"{response.meta['n']:02d}")
        yield from self.next_sub_category(response.meta, node)

    def sub_categories_failed(self, failure):
        yield from self.next_sub_category(failure.request.meta, None)

    def next_sub_category(self, meta, node):
        cats = meta["cats"]
        if node:
            print("PARSING CATEGORY:", node["name"], node["url"], flush=True)
            cats.append(node)

        if len(cats) < meta["expected"] and meta["n"] < 99:
            yield self.probe_request(meta["parent_id"], meta["n"] + 1, self.parse_sub_categories,
                                     self.sub_categories_failed, meta)
            return

        category_item = meta["item"]
        if not cats:
            print(f"NO CATEGORIES FOUND FOR: {category_item['category_name']}")
            yield category_item
            return

        # Start crawling the identified categories' children sequentially
        yield from self.start_sub_sub(category_item, cats, 0)

    # ------------------------------------------- LEVEL 3: sub-categories ("types")
    def start_sub_sub(self, category_item, cats, idx):
        cat = cats[idx]
        if cat["sub_expected"] == 0:
            yield from self.finish_category(category_item, cats, idx, [])
            return
        meta = {"item": category_item, "cats": cats, "idx": idx,
                "parent_id": cat["id"], "expected": cat["sub_expected"], "subs": []}
        yield self.probe_request(cat["id"], 1, self.parse_sub_sub_categories,
                                 self.sub_sub_categories_failed, meta)

    def parse_sub_sub_categories(self, response):
        node = self.read_node(response, response.meta["parent_id"] + f"{response.meta['n']:02d}")
        yield from self.next_sub_sub(response.meta, node)

    def sub_sub_categories_failed(self, failure):
        yield from self.next_sub_sub(failure.request.meta, None)

    def next_sub_sub(self, meta, node):
        subs = meta["subs"]
        if node:
            print("    SUB-SUB CATEGORY FOUND")
            print("    NAME:", node["name"])
            print("    URL:", node["url"], flush=True)
            subs.append({
                "category_name": node["name"],
                "category_url": node["url"],
                "category_level": 3,
            })

        if len(subs) < meta["expected"] and meta["n"] < 99:
            yield self.probe_request(meta["parent_id"], meta["n"] + 1, self.parse_sub_sub_categories,
                                     self.sub_sub_categories_failed, meta)
            return

        yield from self.finish_category(meta["item"], meta["cats"], meta["idx"], subs)

    def finish_category(self, category_item, cats, idx, subs):
        cat = cats[idx]
        # Append this category package directly into the master container
        category_item["subcategories"].append({
            "category_name": cat["name"],
            "category_url": cat["url"],
            "category_level": 2,
            "subcategories": subs,
        })

        next_idx = idx + 1
        if next_idx < len(cats):
            yield from self.start_sub_sub(category_item, cats, next_idx)
        else:
            print()
            print("SENDING COMPLETED NESTED CATEGORY TO PIPELINE:", category_item["category_name"], flush=True)
            yield category_item