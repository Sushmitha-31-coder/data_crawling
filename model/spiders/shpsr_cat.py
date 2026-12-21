import scrapy
from urllib.parse import urljoin
from ..items import CategoryItem

class ShpsrCatSpider(scrapy.Spider):
    name = "shpsr_cat"
    allowed_domains = ["www.shoppster.rs"]
    start_urls = ["https://www.shoppster.rs"]

    domain="https://www.shoppster.rs"

    site_code = "SHPSR"
    category_table = "SHPSR_Categories"

    def parse(self, response):
        resp_data=response.xpath('.//li[@class="main-navigation__checkpoint main-navigation__item-level-1 align-items-center list-unstyled"]')
        for prd_data in resp_data:
            cat_url=self.domain+prd_data.xpath('.//a/@href').get()
            print(cat_url)
            cat_name=prd_data.xpath('.//a/text()').get().strip()
            print(cat_name)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]  # Populated via downstream callbacks
            )

            # Request the main category page to find its child subcategories
            yield scrapy.Request(
                url=cat_url,
                callback=self.parse_sub_categories,
                meta={'item': category_item}
            )

    def parse_sub_categories(self, response):
        print("PARSING MAIN CATEGORY RESPONSE URL:", response.url)
        category_item = response.meta['item']

        sub_cat_nodes = response.xpath('.//div[@class="card-container"]')
        
        if not sub_cat_nodes:
            print(f"NO SUB CATEGORIES FOUND FOR: {category_item['category_name']}")
            yield category_item
            return
        
        sub_cat_requests = []
        seen_subcategories = set()
        
        for sub_cat_node in sub_cat_nodes:
            sub_url = self.domain+sub_cat_node.xpath('.//a/@href').get()
            sub_name=sub_cat_node.xpath('.//a/@title').get()
            print(sub_url)
            print(sub_name)
            print('------------------------------------------')

            sub_name = sub_name.strip()
            sub_key = (sub_name.lower(), sub_url)
            
            if sub_key in seen_subcategories:
                continue
            seen_subcategories.add(sub_key)

            sub_cat_requests.append((sub_name, sub_url))

        if not sub_cat_requests:
            yield category_item
            return

        # Start recursively crawling the identified subcategories sequentially
        first_name, first_url = sub_cat_requests[0]
        yield scrapy.Request(
            url=first_url,
            callback=self.parse_sub_sub_categories,
            meta={
                'item': category_item,
                'sub_requests': sub_cat_requests,
                'current_index': 0,
                'current_sub_name': first_name,
                'current_sub_url': first_url
            }
        )

    def parse_sub_sub_categories(self, response):
        print("PARSING SUB-CATEGORY RESPONSE URL:", response.url)
        meta_data = response.meta
        category_item = meta_data['item']
        sub_requests = meta_data['sub_requests']
        idx = meta_data['current_index']
        sub_name = meta_data['current_sub_name']
        sub_url = meta_data['current_sub_url']

        # 3. Extract Sub-Sub Categories / Types (Level 3) from the current Sub-Category Page
        type_nodes = response.xpath('.//div[@class="card-container"]')
        
        sub_subcategories_data = []
        seen_sub_subcategories = set()
        for type_node in type_nodes:
            type_url=self.domain+type_node.xpath('.//a/@href').get()
            type_name=type_node.xpath('.//a/@title').get()
            print(type_url)
            print(type_name)

            type_name = type_name.strip()
            type_key = (type_name.lower(), type_url)
            
            if type_key in seen_sub_subcategories:
                continue
            seen_sub_subcategories.add(type_key)
            
            print("    SUB-SUB CATEGORY FOUND")
            print("    NAME:", type_name)
            print("    URL:", type_url)
            
            sub_subcategories_data.append({
                "category_name": type_name,
                "category_url": type_url,
                "category_level": 3,
            })

        # Append this subcategory package directly into the master container
        category_item['subcategories'].append({
            "category_name": sub_name,
            "category_url": sub_url,
            "category_level": 2,
            "subcategories": sub_subcategories_data,
        })

        # Check if there are more sub-category URLs remaining for this tree branch
        next_idx = idx + 1
        if next_idx < len(sub_requests):
            next_name, next_url = sub_requests[next_idx]
            yield scrapy.Request(
                url=next_url,
                callback=self.parse_sub_sub_categories,
                meta={
                    'item': category_item,
                    'sub_requests': sub_requests,
                    'current_index': next_idx,
                    'current_sub_name': next_name,
                    'current_sub_url': next_url
                }
            )
        else:
            # All lower tree arrays are nested completely. Pipeline dispatch ready.
            print()
            print("SENDING COMPLETED NESTED CATEGORY TO PIPELINE:", category_item['category_name'], flush=True)
            yield category_item
