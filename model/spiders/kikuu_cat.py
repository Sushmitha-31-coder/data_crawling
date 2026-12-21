import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem


class KikuuCatSpider(scrapy.Spider):
    name = "kikuu_cat"
    allowed_domains = ["kikuu.com"]
    start_urls = ["https://www.kikuu.com.gh/api/common/categories"]

    site_code = "KIKUU"
    category_table = "KIKUU_Categories"

    headers={'accept':'*/*',
        'accept-language':'en-US,en;q=0.9',
        'cookie':'_csrf=W0BVEk0Xn0frGe3nx5lvXSuw; _gcl_au=1.1.1419640907.1791953058; _ga=GA1.1.1356076228.1791953058; sajssdk_2015_cross_new_user=1; sensorsdata2015jssdkcross=%7B%22distinct_id%22%3A%221a138b9b95559c-07d017771b75ff-26071d51-1474560-1a138b9b95610d7%22%2C%22first_id%22%3A%22%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%3A%22%E7%9B%B4%E6%8E%A5%E6%B5%81%E9%87%8F%22%2C%22%24latest_search_keyword%22%3A%22%E6%9C%AA%E5%8F%96%E5%88%B0%E5%80%BC_%E7%9B%B4%E6%8E%A5%E6%89%93%E5%BC%80%22%2C%22%24latest_referrer%22%3A%22%22%7D%2C%22%24device_id%22%3A%221a138b9b95559c-07d017771b75ff-26071d51-1474560-1a138b9b95610d7%22%7D; _fbp=fb.2.1791953058573.769992913328237629; _ga_8H79GETX8H=GS2.1.s1791953058$o1$g1$t1791954005$j38$l0$h0',
        'if-none-match':'W/"da8b-WNjVYoIK4BirNHP37CDm1LlCpK8"',
        'priority':'u=1, i',
        'referer':'https://www.kikuu.com.gh/',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36'}

    # async def start(self):
    #     url = "https://www.kikuu.com.gh/api/common/categories"
    #     yield scrapy.Request(url,  callback=self.parse)

    domain="https://www.kikuu.com.gh/api/marketing/products/category?page=1&pagesize=40&belongCategory="
    def parse(self, response):
        # print(response.text)
        json_data=json.loads(response.text)
        data=json_data['obj']
        for cat_data in data:
            cat_id=cat_data['categoryId']
            cat_url=self.domain+str(cat_id)
            cat_name=cat_data['categoryName']
            print(cat_url)
            print(cat_name)
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )
            sub_data=cat_data['subCategorys']
            for sub_cat_data in sub_data:
                sub_cat_id=sub_cat_data['categoryId']
                sub_cat_url=self.domain+str(sub_cat_id)
                sub_cat_name=sub_cat_data['categoryName']
                print(sub_cat_url)
                print(sub_cat_name)

                sub_subcategories_list = []
                type_data=sub_cat_data['subCategorys']
                for ty_data in type_data:
                    type_id=ty_data['categoryId']
                    type_url=self.domain+str(type_id)
                    type_name=ty_data['categoryName']
                    print(type_url)
                    print(type_name)

                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                        })

                category_item['subcategories'].append({
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    "sub_subcategories": sub_subcategories_list,
                })

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
            print('-----------------------------------------------')



        # resp_data=response.xpath('.//div[@class="dropdown-items border-0 top-0 row collapse"]')
        # for cat_data in resp_data:
        #     cat_name = cat_data.xpath('normalize-space(string(./a[contains(@class,"subnavigation-title")]))').get()
        #     cat_href = cat_data.xpath('./a[contains(@class,"subnavigation-title")]/@href').get()
        #     cat_url = response.urljoin(cat_href)
        #     print('-----------------CAT--------------------------')
        #     print(cat_name)
        #     print(cat_url)
        #     # category_item = CategoryItem(
        #     #     category_name=cat_name,
        #     #     category_url=cat_url,
        #     #     parent_id=1,
        #     #     category_table=self.category_table,
        #     #     category_level=1,
        #     #     subcategories=[]
        #     # )

        #     for sub in cat_data.xpath('.//div[contains(@class,"dropdown-item")]/a'):
        #         sub_cat_name=sub.xpath('normalize-space(string(.))').get()
        #         sub_cat_url= response.urljoin(sub.xpath('./@href').get())
        #         print('-----------------sub CAT--------------------------')
        #         print(sub_cat_name)
        #         print(sub_cat_url)

        #     #     category_item['subcategories'].append({
        #     #         "category_name": sub_cat_name,
        #     #         "category_url": sub_cat_url,
        #     #         "category_level": 2,
        #     #         # "subcategories": sub_subcategories_list,
        #     #     })

        #     # # Send the complete nested structural branch directly to your pipeline
        #     # print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
        #     # yield category_item
            
        #     # print('---------------------------------------------------------------------')
                