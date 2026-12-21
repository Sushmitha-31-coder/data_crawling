import scrapy
from urllib.parse import urljoin
from ..items import CategoryItem


class AmzitcatSpider(scrapy.Spider):
    name = "amzitcat"
    allowed_domains = ["www.amazon.it"]
    start_urls = ["https://www.amazon.it/-/en/gp/browse.html?node=6198092031"]
    headers = {
        'Accept':' text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7' ,
        'Service-Worker-Navigation-Preload':' true' ,
        'Upgrade-Insecure-Requests':' 1' ,
        'User-Agent':' Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0' ,
        'device-memory':' 32' ,
        'downlink':' 10' ,
        'dpr':' 1.25' ,
        'ect':' 4g' ,
        'rtt':' 150' ,
        'sec-ch-device-memory':' 32' ,
        'sec-ch-dpr':' 1.25' ,
        'sec-ch-ua':' "Chromium";v="154", "Microsoft Edge";v="154", "Not A(Brand";v="99"' ,
        'sec-ch-ua-full-version-list':' "Chromium";v="154.0.8037.58", "Microsoft Edge";v="154.0.4258.37", "Not A(Brand";v="99.0.0.0"' ,
        'sec-ch-ua-mobile':' ?0' ,
        'sec-ch-ua-platform':' "Windows"' ,
        'sec-ch-ua-platform-version':' "19.0.0"' ,
        'sec-ch-viewport-width':' 815' ,
        'viewport-width':' 815'}

    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'DEFAULT_REQUEST_HEADERS': {
            'Accept':' text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7' ,
        'Service-Worker-Navigation-Preload':' true' ,
        'Upgrade-Insecure-Requests':' 1' ,
        'User-Agent':' Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0' ,
        'device-memory':' 32' ,
        'downlink':' 10' ,
        'dpr':' 1.25' ,
        'ect':' 4g' ,
        'rtt':' 150' ,
        'sec-ch-device-memory':' 32' ,
        'sec-ch-dpr':' 1.25' ,
        'sec-ch-ua':' "Chromium";v="154", "Microsoft Edge";v="154", "Not A(Brand";v="99"' ,
        'sec-ch-ua-full-version-list':' "Chromium";v="154.0.8037.58", "Microsoft Edge";v="154.0.4258.37", "Not A(Brand";v="99.0.0.0"' ,
        'sec-ch-ua-mobile':' ?0' ,
        'sec-ch-ua-platform':' "Windows"' ,
        'sec-ch-ua-platform-version':' "19.0.0"' ,
        'sec-ch-viewport-width':' 815' ,
        'viewport-width':' 815'
        },
        'ROBOTSTXT_OBEY': False # Amazon's robots.txt restricts most scraping
    }

    site_code = "AMZNIT"
    category_table = "AMZNIT_Categories"

    domain="https://www.amazon.it"

    async def start(self):
        url="https://www.amazon.it/-/en/gp/browse.html?node=6198092031"
        yield scrapy.Request(url=url, headers=self.headers, callback=self.parse)

    def parse(self, response):
        print('---------------------------------------')
        print(response.url)
        main_categories=response.xpath('.//div[@id="nav-xshop"]//li[@class="nav-li"]')
        print(main_categories)
        for index, main_cat_node in enumerate(main_categories):
            # Safely extract text (handles cases where text() might return None)
            cat_data = main_cat_node.xpath('.//a/text()').get()
            if not cat_data:
                continue
            cat_data = cat_data.strip()
            print(cat_data)
            print('-----------------cat_dat------------------')
            # Corrected: Used Python's 'in' operator and 'and' logic
            # if cat_data in ["Beauty & Personal Care","Household, Health & Baby Care","Grocery & Gourmet Foods"]:
            if cat_data in ["Beauty","Health & Personal Care","Grocery","Baby"]:
                # Corrected: 'self.domain' spelling assumed, change to self.domain if needed
                cat_url = self.domain + main_cat_node.xpath('.//a/@href').get()
                cat_name = cat_data
                
                # Moved inside the 'if' block so it only prints matching categories
                print(cat_url)
                print(cat_name)

                # Initialize a CategoryItem container for this main branch path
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
        print('cat_url', response.url)
        category_item = response.meta['item']

        sub_cat_data=response.xpath('.//li[@class="a-spacing-micro apb-browse-refinements-indent-2"]')

        if not sub_cat_data:
            print(f"NO SUB CATEGORIES FOUND FOR: {category_item['category_name']}")
            yield category_item
            return

        sub_cat_requests = []
        seen_subcategories = set()

        for sub_cat in sub_cat_data:
            sub_url=self.domain+sub_cat.xpath('.//a/@href').get()
            sub_name=sub_cat.xpath('.//span[@dir="auto"]/text()').get().strip()
            print(sub_url)
            print(sub_name)
            # sub_data=sub_cat_name+"}"+sub_cat_url
            # with open ('sub_data.csv', 'a+') as f1:
            #     f1.write(sub_data+'\n')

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
        print('sub_cat_url',response.url)
        sub_cat_url=response.url

        meta_data = response.meta
        category_item = meta_data['item']
        sub_requests = meta_data['sub_requests']
        idx = meta_data['current_index']
        sub_name = meta_data['current_sub_name']
        sub_url = meta_data['current_sub_url']

        type_details = response.xpath('.//ul[@aria-labelledby="n-title" and @class="a-unordered-list a-nostyle a-vertical a-spacing-medium"]//li[@class="a-spacing-micro apb-browse-refinements-indent-2"]')
        # print('type_data', type_details)
        # if type_details == []:

        sub_subcategories_data = []
        seen_sub_subcategories = set() 

        for type_data in type_details:
            # print(type_data)
            type_url=self.domain+type_data.xpath('.//a/@href').get().split('&rnid')[0]+"&s=popularity-rank&fs=true"
            type_name=type_data.xpath('.//span[@dir="auto"]/text()').get()
            print('type_url',type_url)
            print('type_name',type_name)
            # if type_name is not None:
            #     ty_data=sub_cat_url+"}"+type_url+"}"+type_name
            #     with open ('type_data.csv', 'a+') as f1:
            #         f1.write(ty_data+'\n')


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
            


