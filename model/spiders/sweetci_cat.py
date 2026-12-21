import re
import scrapy
from urllib.parse import quote, urljoin, urlsplit
from ..items import CategoryItem

class SweetciCatSpider(scrapy.Spider):
    name = "sweetci_cat"
    allowed_domains = ["www.sweetcare.com"]
    start_urls = ["https://www.sweetcare.com/ci"]

    domine = "https://www.sweetcare.com/ci"

    site_code = "SWEETCI"
    category_table = "SWEETCI_Categories"

    custom_settings = {
        "DOWNLOAD_DELAY": 0.1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

    # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "ef9eec76a1304f0b850ecb48b79afc8e",
        # "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }

    # SECTION filter on a category page = level 2
    SECTION_XPATH = '//ul[@id="facet_sections"]//a[@data-facet-value]'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seen_main = set()

    @staticmethod
    def clean_name(text):
        """'Bath & Shower (23)' -> 'Bath & Shower'"""
        text = ' '.join(text.split())
        return re.sub(r'\s*\(\s*\d[\d.,\s]*\)$', '', text)

    def get_section_children(self, response, parent_url, level):
        """The filter links point to '#', so each URL is built from the name."""
        base = parent_url.split('?')[0].rstrip('/')
        children = {}

        for node in response.xpath(self.SECTION_XPATH):
            # the attribute holds the name without the product count
            name = ' '.join(node.xpath('./@data-facet-value').get().split())
            if not name:
                continue

            # 'Eyes & Brows' -> ?sc=Eyes%20%26%20Brows_
            key = node.xpath('./@data-facet-key').get(default='sc')
            url = f"{base}?{key}={quote(name, safe='')}_"
            children[url] = {
                "category_name": name,
                "category_url": url,
                "category_level": level,
                "subcategories": [],
            }

        return list(children.values())

    def debug_page(self, response, level):
        """Show why a page gave no children and keep its HTML for checking."""
        hrefs = response.xpath('//a[@href]/@href').getall()
        sample = [h for h in hrefs if '/c/' in h or '/cm/' in h][:15]
        self.logger.warning(
            "NO LEVEL %s on %s | status=%s links=%s sample=%s",
            level, response.url, response.status, len(hrefs), sample,
        )
        if level == 2:
            slug = response.url.rstrip('/').split('/')[-1]
            with open(f"debug_{slug}.html", "wb") as f:
                f.write(response.body)

    def parse(self, response):
        """Home page: collect its menu, then open the other department tabs."""
        yield from self.parse_department(response)

        for node in response.xpath('//a[@href]'):
            text = ' '.join(' '.join(node.xpath('.//text()').getall()).split())
            if text.upper() in ("WOMEN", "MEN", "MOM & BABY"):
                yield scrapy.Request(
                    urljoin(self.domine, node.xpath('./@href').get().strip()),
                    callback=self.parse_department,
                )

    def parse_department(self, response):
        # LEVEL 1: /ao/cm/{cat} or /ao/cm/{department}/{cat}
        for node in response.xpath('//a[contains(@href, "/ao/cm/")]'):
            url = urljoin(self.domine, node.xpath('./@href').get().strip())
            path = urlsplit(url).path.rstrip('/')
            name = ' '.join(' '.join(node.xpath('.//text()').getall()).split())

            if not re.fullmatch(r'/ao/cm/(?:[^/]+/)?[^/]+', path):
                continue
            if not name or name.upper() in ("WOMEN", "MEN", "MOM & BABY"):
                continue
            if path in self.seen_main:
                continue
            self.seen_main.add(path)

            print("MAIN CATEGORY:", name, self.domine + path)
            category_item = CategoryItem(
                parent_id=1,
                category_table=self.category_table,
                category_name=self.clean_name(name),
                category_url=self.domine + path,
                category_level=1,
                subcategories=[],
            )
            yield self.next_request(category_item)

    def next_request(self, category_item):
        """Open the main category page to read its sub-categories."""
        return scrapy.Request(
            url=category_item["category_url"],
            callback=self.parse_sub_categories,
            errback=self.handle_error,
            meta={"item": category_item},
            dont_filter=True,
        )

    def parse_sub_categories(self, response):
        category_item = response.meta["item"]
        children = self.get_section_children(response, category_item["category_url"], 2)
        if not children:
            self.debug_page(response, 2)

        for child in children:
            print("    LEVEL 2", child["category_name"], child["category_url"])

        category_item["subcategories"] = children
        print("SENDING COMPLETED NESTED CATEGORY TO PIPELINE:", category_item["category_name"], flush=True)
        yield category_item

    def handle_error(self, failure):
        """Still save the main category if its page fails."""
        category_item = failure.request.meta["item"]
        self.logger.error("FAILED: %s (%s)", category_item["category_url"], failure.value)
        yield category_item