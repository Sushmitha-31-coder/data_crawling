import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class MetpkCatSpider(scrapy.Spider):
    name = "metpk_cat"
    allowed_domains = ["www.metro-online.pk"]
    start_urls = ["https://www.metro-online.pk/api/client/categories/list"]

    site_code = "METPK"
    category_table = "METPK_Categories"

    headers={
        'accept':'application/json, text/plain, */*',
        'accept-language':'en-US,en;q=0.9',
        'ares-last-signal-flush':'0.40765563606453614',
        'authorization':'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySUQiOjE1MDE0NDU2MzAsImd1ZXN0SUQiOiJnXzhlZTlkMDZiOTlkMDYwM2IxMGM4OGJkMGQ4OTY0N2U0IiwiaXNHdWVzdCI6dHJ1ZSwiaXNTdXBlckFkbWluIjpmYWxzZSwianRpIjoiMjZhMzEyNjYxYjZiZTQyM2M5ODZkZDViM2M0NGEyZTgiLCJpYXQiOjE3OTE0NTYyNjUsImV4cCI6MTc5NDA0ODI2NX0.Vd1HVuJdow6Q07cdvXLuc7Y9HKQ54ERKdYy_5YeCF9M',
        'bdz-playback-state':'1791456536100_11988194911643',
        'cookie':'_gcl_au=1.1.2032317642.1791456265; _ga=GA1.1.661006628.1791456266; __dn_support_check__=; __dn_a=H4sIAAAAAAAACgXBQQ5DIQgFwLu8tSQfRBFvo4hJF1112fTunfnihYnFlXtNJk0%2FpFIH%2BXOVZFu1IWKrLxQcTOQz6g1XWjmEtF4l9%2BvUx86uaXZEUBCYQMEHEyFh3iwpNBtp00NrWyNn5qtD922Bgjcm%2F%2F6kLLaSjwAAAA%3D%3D; _fbp=fb.1.1791456266093.959785209529905864; _clck=w23lo5%5E2%5Ega4%5E0%5E2472; _clsk=1df6pu%5E1791456268364%5E1%5E1%5En.clarity.ms%2Fcollect; _ga_LTXCEPCSFJ=GS2.1.s1791456265$o1$g1$t1791456535$j60$l0$h622915861; guest_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySUQiOjE1MDE0NDU2MzAsImd1ZXN0SUQiOiJnXzhlZTlkMDZiOTlkMDYwM2IxMGM4OGJkMGQ4OTY0N2U0IiwiaXNHdWVzdCI6dHJ1ZSwiaXNTdXBlckFkbWluIjpmYWxzZSwianRpIjoiMjZhMzEyNjYxYjZiZTQyM2M5ODZkZDViM2M0NGEyZTgiLCJpYXQiOjE3OTE0NTYyNjUsImV4cCI6MTc5NDA0ODI2NX0.Vd1HVuJdow6Q07cdvXLuc7Y9HKQ54ERKdYy_5YeCF9M',
        'platform':'web',
        'priority':'u=1, i',
        'referer':'https://www.metro-online.pk/home',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36',
        'x-client-sent-at':'1791456536113'
    }
    async def start(self):
        url="https://www.metro-online.pk/api/client/categories/list"

        yield scrapy.Request(url=url, headers=self.headers, callback=self.parse)

    def parse(self, response):
        print(response.url)
        json_data=json.loads(response.text)
        prd_data=json_data['food']
        for cat_data in prd_data:
            print('-----------------cat-----------------------')
            cat_name=cat_data['name']
            cat_string=cat_data['name'].replace(' ','+')
            cat_id=cat_data['id']
            cat_url="https://www.metro-online.pk/api/client/categories/"+str(cat_id)+"/products?categoryName="+str(cat_string)+"&store=10&page=1"
            print(cat_name)
            print(cat_url)
            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )
            print('----------------sub_cat------------------------------------------')

            sub_cat_data=cat_data['children']
            for i in sub_cat_data:
                sub_cat_name=i['name']
                sub_cat_string=i['name'].replace(' ','+')
                sub_cat_id=i['id']
                sub_cat_url="https://www.metro-online.pk/api/client/categories/"+str(sub_cat_id)+"/products?categoryName="+str(sub_cat_string)+"&store=10&page=1"
                print(sub_cat_name)
                print(sub_cat_url)

                sub_subcategories_list = []
                print('--------------type---------------------')
                if 'children' in i:
                    type_data=i['children']
                    for k in type_data:
                        type_name=k['name']
                        type_string=k['name'].replace(' ','+')
                        type_id=k['id']
                        type_url="https://www.metro-online.pk/api/client/categories/"+str(type_id)+"/products?categoryName="+str(type_string)+"&store=10&page=1"
                        # type_url="https://www.metro-online.pk/api/client/categories/"+k['full_path']
                        print(type_name)
                        print(type_url)

                        sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                        })
                        sub_type_list=[]
                        print('-----------------sub_type---------------')

                        if 'children' in k:
                            sub_type_data=k['children']
                            for m in sub_type_data:
                                sub_type_name=m['name']
                                sub_type_string=m['name'].replace(' ','+')
                                sub_type_id=m['id']
                                sub_type_url="https://www.metro-online.pk/api/client/categories/"+str(sub_type_id)+"/products?categoryName="+str(sub_type_string)+"&store=10&page=1"

                                print(sub_type_name)
                                print(sub_type_url)

                                
                                sub_type_list.append({
                                "category_name": sub_type_name,
                                "category_url": sub_type_url,
                                "category_level": 4,
                                })
                                
                category_item['subcategories'].append({
                    "category_name": sub_cat_name,
                    "category_url": sub_cat_url,
                    "category_level": 2,
                    "subcategories": sub_subcategories_list,
                })

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
        print('----------------------------------------------------------------------')
