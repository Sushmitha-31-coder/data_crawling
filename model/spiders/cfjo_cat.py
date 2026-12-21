import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class CfjoCatSpider(scrapy.Spider):
    name = "cfjo_cat"
    allowed_domains = ["www.hypermax.com.jo"]
    start_urls = ["https://www.hypermax.com.jo/api/v1/menu?lang=en&latitude=31.9804777&longitude=35.8354861"]
    domain="https://www.hypermax.com.jo/mafjor/en"
    site_code = "CFJO"
    category_table = "CFJO_Categories"

    headers={'accept':'application/json',
        'accept-language':'en-US,en;q=0.9',
        'access-control-allow-credentials':'true',
        'appflavour':'hypermax',
        'appid':'Reactweb',
        'channel':'c4online',
        'content-type':'application/json; charset=utf-8',
        'cookie':'maf-session-id=4A938166-3D1D-4605-8472-13FAA693E799; selectedTabData={"selectedTabId":"137","productType":"ANY","serviceTypes":"SLOTTED|DEFAULT","pagePath":"Homepage_new_theme","pageType":"Homepage","pageId":"4637","pageUid":"scheduled_revamp_test"}; tabInfo=SLOTTED|DEFAULT#ANY,EXPRESS#ANY,ANY#NONFOOD; mafjor-preferred-delivery-area=Khalda - Amman; JSESSIONID=B69A6EA47386EB172041BBEEAFF99A74; _uetsid=7bbaab10c18511f1b4cb39e938b9d0ec; _uetvid=7bbac050c18511f197457b452c775191; _clck=96ufdk%5E2%5Ega3%5E0%5E2470; _clsk=wpxjvl%5E1791349719435%5E1%5E1%5Et.clarity.ms%2Fcollect; future-express-delivery=false; storeInfo=mafjor|en|JOD; AKA_A2=A; ak_bmsc=E9D2D69EC18D0F94229DFB7C57B27106~000000000000000000000000000000~YAAQSZUjF7yqS/CgAQAAcdLZFAGZnSu0MGiFwEHmfTOxRXWgcUqbf0U2LicWGOaE0RhoGUxEcGtUxfR6zUNzkU4w37QhCtEzBVhHGP8OyZH5r2HT1ZFYpIb8lbg3NyxHcl2fguhUdx/5IwV3ARE3qQcXzjMaCvQgsVcnI3pNjXa8HvxBQLduIg72eO4yJWxC4JW/AQI3laWGxzqM1I75IGBwP32PG2wt8N83OQUSSht/1Zx4RhkdSbfhPSHIs5EsbDLhpdPVXfl03zt8IYeSRdtinMD0aWHJ88X/3v8QFdNTLcP9p0lrV2WgeIf9DO7UYa8oAGpdLDBZIloNK5xTwCHYvB+70L1cvn5PIsHL3+rR9EasuTaoUt8ph2UxtJEGT3l2ofT3anfz+hvMuMwfmJ+p; posInfo=food=040_Zone01,nonfood=040_Zone01,express=J11_Zone01',
        'currency':'JOD',
        'env':'prod',
        'hashedemail':'anonymous',
        'if-modified-since':'Tue, 06 Oct 2026 12:57:27 GMT',
        'if-none-match':'W/"aaf18-tQRuWMbK7gG+rEbabLuL7tVeq34"',
        'lang':'en',
        'langcode':'en',
        'latitude':'31.9804777',
        'longitude':'35.8354861',
        'mw_sellerflex_enabled':'false',
        'newrelic':'eyJ2IjpbMCwxXSwiZCI6eyJ0eSI6IkJyb3dzZXIiLCJhYyI6IjMzNTU3MjAiLCJhcCI6IjExMzQ2Njc5MTYiLCJpZCI6ImI1ZGM3MjE2YWU0ZmYwZWIiLCJ0ciI6IjBjNDA0ZWQ1YTZlNzU0MDJkOWJkZTc2ZDM4ODE3YzZkIiwidGkiOjE3OTEzNTExODI2OTJ9fQ==',
        'posinfo':'food=040_Zone01,nonfood=040_Zone01,express=J11_Zone01',
        'priority':'u=1, i',
        'producttype':'ANY',
        'referer':'https://www.hypermax.com.jo/mafjor/en',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'servicetypes':'SLOTTED|DEFAULT',
        'storeid':'mafjor',
        'traceparent':'00-0c404ed5a6e75402d9bde76d38817c6d-b5dc7216ae4ff0eb-01',
        'tracestate':'3355720@nr=0-1-3355720-1134667916-b5dc7216ae4ff0eb----1791351182692',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36',
        'userid':'anonymous',
        'x-maf-account':'hypermax',
        'x-maf-env':'prod',
        'x-maf-revamp':'true',
        'x-maf-tenant':'mafretail',
        'x-requested-with':'XMLHttpRequest'
        }

    async def start(self):
       
        url="https://www.hypermax.com.jo/api/v1/menu?lang=en&latitude=31.9804777&longitude=35.8354861"
        yield scrapy.Request(url, headers = self.headers,  callback=self.parse)

    def parse(self, response):
        print("\n############################################")
        print("CARREFOUR UAE CATEGORY SPIDER (SINGLE PARSE)")
        print("############################################\n")
        
        try:
            json_data = json.loads(response.text)
        except Exception as e:
            self.logger.error(f"Failed to parse JSON response: {e}")
            return

        # Handle structural differences if data is a direct list or a dict key
        main_categories = json_data if isinstance(json_data, list) else json_data.get('categories', [])
        
        for index, cat_data in enumerate(main_categories):
           

            main_name = cat_data.get('title').strip()
            main_path = cat_data.get('url')
            if not main_name or not main_path:
                continue
            main_url = self.domain+main_path

            # --- LEVEL 1: Main Category Container ---
            category_item = CategoryItem(
                category_name=main_name,
                category_url=main_url,
                parent_id=1,
                category_table=self.category_table,
                category_level=1,
                subcategories=[]
            )

            # --- LEVEL 2: Sub-Categories Loop ---
            for sub_cat_data in cat_data.get('children', []):
                sub_name = sub_cat_data.get('title') .strip()
                sub_path = sub_cat_data.get('url')
                if not sub_name or not sub_path:
                    continue
                sub_url = self.domain+sub_path

                sub_subcategories_list = []

                # --- LEVEL 3: Sub-Sub Categories / Types Loop ---
                for type_data in sub_cat_data.get('children', []):
                    type_name = type_data.get('title').strip()
                    type_path = type_data.get('url') or type_data.get('href')
                    if not type_name or not type_path:
                        continue
                    type_url =self.domain+type_path

                    # Append to Level 3 list
                    sub_subcategories_list.append({
                        "category_name": type_name,
                        "category_url": type_url,
                        "category_level": 3,
                    })

                # Append Level 2 blocks (which now include their compiled Level 3 children)
                category_item['subcategories'].append({
                    "category_name": sub_name,
                    "category_url": sub_url,
                    "category_level": 2,
                    "subcategories": sub_subcategories_list,
                })

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item