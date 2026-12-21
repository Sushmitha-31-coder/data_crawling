import scrapy
from urllib.parse import urljoin
from ..items import CategoryItem


class KicksspiderSpider(scrapy.Spider):
    name = "kicksspider"
    allowed_domains = ["www.kicks.no", "kicks.no"]
    start_urls = ["https://www.kicks.no"]
    domine = "https://www.kicks.no"
    
    site_code = "kicks"
    category_table = "kicks_Categories"
    
    def parse(self, response):
        print()
        print("############################################")
        print("KICKS CATEGORY SPIDER")
        print("############################################")
        print("STATUS:", response.status)
        print("URL:", response.url)
        print()
        
        # 1. Extract Main Categories from Home Page
        main_categories = response.xpath('.//div[@class="CarouselViewport__Viewport-sc-sqcyvu-0 hxJcqf"]//div[@class="CarouselViewport__Slide-sc-sqcyvu-2 iZJXIc"]')
        print("TOTAL MAIN CATEGORIES:", len(main_categories), flush=True)
        
        for index, main_cat_node in enumerate(main_categories):
            # Skip the first 3 main categories as requested in your snippet
            if index < 3:
                print("SKIPPING MAIN CATEGORY INDEX:", index, flush=True)
                continue

            main_url = main_cat_node.xpath('.//a/@href').get()
            if main_url:
                main_url = urljoin(self.domine, main_url)
                
            main_name = main_cat_node.xpath('.//p[@class="Body__StyledBody-sc-ueview-0 fznvTl"]/text()').get()
            if main_name is None and main_url:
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
                meta={'item': category_item}
            )

    def parse_sub_categories(self, response):
        print("PARSING MAIN CATEGORY RESPONSE URL:", response.url)
        category_item = response.meta['item']
        
        # 2. Extract Sub-Categories (Level 2) from the current Main Category Page
        sub_cat_nodes = response.xpath('.//div[@class="CarouselViewport__Container-sc-sqcyvu-1 kZyxDh"]//div[@class="CarouselViewport__Slide-sc-sqcyvu-2 iZJXIc"]')
        
        if not sub_cat_nodes:
            print(f"NO SUB CATEGORIES FOUND FOR: {category_item['category_name']}")
            yield category_item
            return

        sub_cat_requests = []
        seen_subcategories = set()
        
        for sub_cat_node in sub_cat_nodes:
            sub_url = sub_cat_node.xpath('.//a/@href').get()
            if sub_url:
                sub_url = urljoin(self.domine, str(sub_url))
                
            sub_name = sub_cat_node.xpath('.//p[@class="Body__StyledBody-sc-ueview-0 fznvTl"]/text()').get()
            if sub_name is None and sub_url:    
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
        type_nodes = response.xpath('.//div[@class="CarouselViewport__Container-sc-sqcyvu-1 kZyxDh"]//div[@class="CarouselViewport__Slide-sc-sqcyvu-2 iZJXIc"]')
        
        sub_subcategories_data = []
        seen_sub_subcategories = set()
        
        for type_node in type_nodes:
            type_url = type_node.xpath('.//a/@href').get()
            if type_url:
                type_url = urljoin(self.domine, type_url)
                
            type_name = type_node.xpath('.//p[@class="Body__StyledBody-sc-ueview-0 fznvTl"]/text()').get()
            if type_name is None and type_url:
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
