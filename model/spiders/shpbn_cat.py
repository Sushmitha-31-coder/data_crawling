import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem


class ShpbnCatSpider(scrapy.Spider):
    name = "shpbn_cat"
    allowed_domains = ["www.shwapno.com"]
    start_urls = ["https://www.shwapno.com"]

    site_code = "SHPBN"
    category_table = "SHPBN_Categories"

    headers={
        'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language':'en-US,en;q=0.9',
        'cache-control':'max-age=0',
        'cookie':'cuid=6acdd4da2d169e9de1da2439; cf_clearance=SH.FqbhVD0_Retv_7Lb0ndwyRmjWfh7WcLUm9gBcW_w-1791874267-1.2.1.1-tHmvpfK6rh82uwtiJoksy8jvStFhcrc7rOZTUOxEIdr3KyulLAfS55igEqBsA4Oo5nqDMuA7Uh9TvehzFXNmlyiWByMfwXsputglN3DzbGGt0CBUljW5s6d2ju3fjB0HlNFNSSZbXKwGzvdfWU.o8uGtfE4QkMf8edjyjxjoIQHkDkr1p.EFeZtct2Kw9uzmLBRXEdu4BMxmfNuK1LHgQc9Vma_fZNqxj304nfsLldc4fgsEddxcuQNz83_L2k.84iazlsbh2LWEOX9EAucOIhEaIyMPQGGkvBnDvCJkH4AHNNOB2dkjoa8em6A5WK8VjyAloHpM548vORyIgiv0SlmOyQGF0Id62BjGKJGnmfQ; _gcl_au=1.1.1142917065.1791874269; _ga=GA1.1.1935433479.1791874269; _clck=9vguyf%5E2%5Ega9%5E0%5E2477; _fbp=fb.1.1791874269520.958189706448298312; _clsk=khp85v%5E1791874270196%5E1%5E1%5Ei.clarity.ms%2Fcollect; _nc_=true; _ds_=65eb62a4452e887cd78e256b; _ga_3R50MQ1P3H=GS2.1.s1791874269$o1$g1$t1791874442$j47$l0$h0',
        'priority':'u=0, i',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'document',
        'sec-fetch-mode':'navigate',
        'sec-fetch-site':'same-origin',
        'sec-fetch-user':'?1',
        'upgrade-insecure-requests':'1',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36'
            }

    domain = "https://www.shwapno.com"
    async def start(self):
        url = "https://www.shwapno.com"
        yield scrapy.Request(url, headers=self.headers,callback=self.parse)

    def parse(self, response):
        base = '//ul[contains(@class,"megamenu-item-list")]/li'

        for cat in response.xpath(base):
            cat_name = cat.xpath('normalize-space(./a/text())').get()
            cat_url = response.urljoin(cat.xpath('./a/@href').get())

            print('cat_name;',cat_name)
            print('cat_url;',cat_url)

            category_item = CategoryItem(
                category_name=cat_name,
                category_url=cat_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )
            subs = cat.xpath('./ul/li[a]')  
            for sub in subs:
                sub_name = sub.xpath('normalize-space(./a/text())').get()
                sub_url = response.urljoin(sub.xpath('./a/@href').get())
                print('sub_name;',sub_name)
                print('sub_url;',sub_url)
                types = sub.xpath('./ul/li[a]')

                sub_subcategories_list = []
                for t in types:
                    type_name=t.xpath('normalize-space(./a/text())').get()
                    type_url=response.urljoin(t.xpath('./a/@href').get())
                    print('type_name;',type_name)
                    print('type_url;',type_url)
                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                        })
                
                category_item['subcategories'].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "subcategories": sub_subcategories_list,
                })
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item
            print('------------------------------------------------------------------------------')
                    