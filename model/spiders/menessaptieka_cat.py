import scrapy
from urllib.parse import urljoin, urlparse
from ..items import CategoryItem

class MenessaptiekaCatSpider(scrapy.Spider):
    name = "menessaptieka_cat"
    allowed_domains = ["e-menessaptieka.lv"]
    start_urls = ["https://e-menessaptieka.lv"]
    domine = "https://e-menessaptieka.lv"
 
    site_code = "EMENESSAPTIEKA"
    category_table = "EMENESSAPTIEKA_Categories"
 
    def parse(self, response):
        print()
        print("############################################")
        print("E-MENESSAPTIEKA CATEGORY SPIDER")
        print("############################################")
        print("STATUS:", response.status)
        print("URL:", response.url)
        print()
 
        # 1. Extract Main Categories from Home Page
        main_categories = response.xpath('//div[@data-test="nav-bar-item-primary"]/following-sibling::div[starts-with(@data-test,"nav-bar-item-")]')
        print("TOTAL MAIN CATEGORIES:", len(main_categories), flush=True)
 
        for index, main_cat_node in enumerate(main_categories):
            main_url = main_cat_node.xpath('.//a/@href').get()
            if main_url:
                main_url = urljoin(self.domine, main_url)
 
            # keep only real main categories like /c/medikamenti (skip promos, brands, /c/x/y shortcuts)
            if not main_url:
                continue
            main_path = urlparse(main_url).path.rstrip('/')
            if not main_path.startswith('/c/') or main_path.count('/') != 2:
                print("SKIPPING MAIN CATEGORY INDEX:", index, flush=True)
                continue
 
            main_name = main_cat_node.xpath('normalize-space(.//span[@data-test="nav-bar-trigger-label"])').get()
            if not main_name and main_url:
                main_name = main_url.split('/')[-1].replace('-', ' ')
 
            if not main_name or not main_url:
                continue
 
            main_name = main_name.strip()
 
            print()
            print("============================================")
            print("MAIN CATEGORY")
            print("============================================")
            print("INDEX:", index)
            print("NAME:", main_name)
            print("URL:", main_url)
            print("PARENT ID: 1")
 
            # Initialize a CategoryItem container for this main branch path
            category_item = CategoryItem(
                category_name=main_name,
                category_url=main_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]  # Populated via downstream callbacks
            )
 
            # Request the main category page to find its child subcategories
            yield scrapy.Request(
                url=main_url,
                callback=self.parse_sub_categories,
                meta={'item': category_item, 'main_path': main_path}
            )
 
    def parse_sub_categories(self, response):
        print("PARSING MAIN CATEGORY RESPONSE URL:", response.url)
        category_item = response.meta['item']
        main_path = response.meta['main_path']
 
        # 2. Extract Sub-Categories (Level 2) from the current Main Category Page
        sub_cat_nodes = response.xpath('//div[@data-test="taxon-nav"]//ul[@data-test="taxons-nav-list"]/li')
 
        sub_cat_requests = []
        seen_subcategories = set()
 
        for sub_cat_node in sub_cat_nodes:
            sub_url = sub_cat_node.xpath('.//a/@href').get()
            if sub_url:
                sub_url = urljoin(self.domine, str(sub_url))
 
            if not sub_url:
                continue
 
            # only links directly under this main category
            sub_path = urlparse(sub_url).path.rstrip('/')
            if not sub_path.startswith(main_path + '/') or sub_path.count('/') != main_path.count('/') + 1:
                continue
 
            sub_name = sub_cat_node.xpath('normalize-space(.//a)').get()
            if not sub_name and sub_url:
                sub_name = sub_url.split('/')[-1].replace('-', ' ')
 
            if not sub_name or not sub_url:
                continue
 
            sub_name = sub_name.strip()
            sub_key = (sub_name.lower(), sub_url)
 
            if sub_key in seen_subcategories:
                continue
            seen_subcategories.add(sub_key)
 
            sub_cat_requests.append((sub_name, sub_url))
 
        if not sub_cat_requests:
            # no sub categories means no types, so nothing is inserted
            print(f"NO SUB CATEGORIES FOUND FOR: {category_item['category_name']}")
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
        sub_path = urlparse(sub_url).path.rstrip('/')
 
        # 3. Extract Sub-Sub Categories / Types (Level 3) from the current Sub-Category Page
        type_nodes = response.xpath('//div[@data-test="taxon-nav"]//ul[@data-test="taxons-nav-list"]/li')
 
        sub_subcategories_data = []
        seen_sub_subcategories = set()
 
        for type_node in type_nodes:
            type_url = type_node.xpath('.//a/@href').get()
            if type_url:
                type_url = urljoin(self.domine, type_url)
 
            if not type_url:
                continue
 
            # only links directly under this sub category
            type_path = urlparse(type_url).path.rstrip('/')
            if not type_path.startswith(sub_path + '/') or type_path.count('/') != sub_path.count('/') + 1:
                continue
 
            type_name = type_node.xpath('normalize-space(.//a)').get()
            if not type_name and type_url:
                type_name = type_url.split('/')[-1].replace('-', ' ')
 
            if not type_name or not type_url:
                continue
 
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
 
        # Append this subcategory package only if it has types (no type = no insert)
        if sub_subcategories_data:
            category_item['subcategories'].append({
                "category_name": sub_name,
                "category_url": sub_url,
                "category_level": 2,
                "sub_subcategories": sub_subcategories_data,
            })
        else:
            print(f"NO TYPES FOUND, SKIPPING SUB CATEGORY: {sub_name}")
 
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
            if category_item['subcategories']:
                print()
                print("SENDING COMPLETED NESTED CATEGORY TO PIPELINE:", category_item['category_name'], flush=True)
                yield category_item
            else:
                print(f"NO TYPES UNDER ANY SUB CATEGORY, NOT INSERTING: {category_item['category_name']}")