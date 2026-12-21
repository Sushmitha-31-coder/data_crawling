import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class CarrefourcatSpider(scrapy.Spider):
    name = "carrefourcat"
    allowed_domains = ["www.carrefouruae.com"]
    start_urls = ["https://www.carrefouruae.com/api/v1/menu?lang=en&latitude=25.2171003&longitude=55.3613635"]
    domain="https://www.carrefouruae.com/mafuae/en"

    site_code = "CFUAE"
    category_table = "CFUAE_Categories"

    async def start(self):
        headers={
            'accept':'application/json',
            'accept-language':'en-US,en;q=0.9,en-IN;q=0.8',
            'access-control-allow-credentials':'true',
            'appflavour':'carrefour',
            'appid':'Reactweb',
            'channel':'c4online',
            'content-type':'application/json; charset=utf-8',
            'cookie':'cart_api=v2; AKA_A2=A; maf-session-id=F7A324BB-C4DF-4334-9309-01F8BDDFE594; emirate-code=DUBAI; selectedTabData={"selectedTabId":"80","productType":"ANY","serviceTypes":"SLOTTED|DEFAULT|MKP_GLOBAL|QMKP|QELEC|DIGITAL","pagePath":"New_homepage_standard_June_2025","pageType":"Homepage","pageId":"4044","pageUid":"Scheduled-new"}; posInfo=nonfood=099_Zone01,BULK=072_Zone01,food=072_Zone01,QCOMM=072_Zone01,express=003_Zone01,QELEC=003_Zone01,QMKP=F01_Zone04,QMKP=F04_Zone01; tabInfo=SLOTTED|DEFAULT|MKP_GLOBAL|QMKP|QELEC|DIGITAL#ANY,EXPRESS|QELEC|QMKP|DIGITAL#ANY,QCOMM|DIGITAL#ANY,BULK#ANY,ANY#NONFOOD; posInfo2=nonfood=099_Zone01,BULK=072_Zone01,food=072_Zone01,QCOMM=072_Zone01,express=003_Zone01,QELEC=003_Zone01,QMKP=F01_Zone04|F04_Zone01; mafuae-preferred-delivery-area=DubaiFestivalCity-Dubai; common.mw_sellerflex.enabled=true; _gcl_au=1.1.1017174518.1789995947; __spdt=e48d393abf0c4b2b97b6a83f62579b46; neo_sc=NeotagEncrypt%3AU2FsdGVkX1%2FNOGQUOORz1tQKkVUtTbQfXMJw6hgVguY%3D; nt_page_init_referrer=NeotagEncrypt%3AU2FsdGVkX18xVgdwwYNKc3aBI87kLM3ICHCnJDLUgHpKAfvU8CPBAfSDqa2WQ1HM; nt_page_init_referring_domain=NeotagEncrypt%3AU2FsdGVkX1%2BPH4rxzCuH5d2uQNsgRaasqAwbc54vauk%3D; _ga=GA1.1.1518864109.1789995947; _fbp=fb.1.1789995946954.328049951852456813.AQYCAQMC; _clck=k1t878%5E2%5Eg9n%5E0%5E2455; _scid=JacANvZ1ztn4_aJfrY_sMyC8zM7HxaoI; _tt_enable_cookie=1; _ttp=01M32156JD0DEEN34V8AHYAVQ6_.tt.1.1789995948621; _sctr=1%7C1789929000000; future-express-delivery=false; JSESSIONID=C81703E192AC6F0778F79DC86C24EE1A; nt_user_id=NeotagEncrypt%3AU2FsdGVkX1%2B9eJh3j7z9ONw1GQgZytHTe%2B8fFX4eeBE%3D; nt_trait=NeotagEncrypt%3AU2FsdGVkX19q0HdVpdbJy4o2WhuSVtN7ScWAEse%2Bvv4%3D; nt_group_id=NeotagEncrypt%3AU2FsdGVkX19tHsKXZmR0sIVKhUQPBWbJR6jrnkPVgmY%3D; nt_group_trait=NeotagEncrypt%3AU2FsdGVkX1%2B1ZFRmj%2Fsmo3tvMxKPC4dR7n%2FcdMebHRc%3D; nt_anonymous_id=NeotagEncrypt%3AU2FsdGVkX18rjlaJsZi0RpkkSNuW9Mqvyw%2FldrZ8YTScEVbqr%2FLRapi2o8xhOIEOmqbnUvNmEgb8NCM927sfzw%3D%3D; neo_session=NeotagEncrypt%3AU2FsdGVkX1%2FRrjlsp2tlK2gZHvton2JaTVUduJiDS4%2BUg0Y9yAh9sIYLC8jgzj5zENX1w%2BBl8FGjjb5f%2B9m%2B9TDbveQqjg1XJGf2NvPJjv2%2FJEfVl7vMNwYnZfJFYIrEkywxAmNV6aFZNMqliYDGxQ%3D%3D; cto_bundle=KiGmX19Bc2lhJTJGVERJSzdBOGIyOHJqeEtXN2RCZVlUWk9URFNnaDVYN1Y0VWRWandic05kU1RKQk9YNWJuU0ZneEFDdWJ4WkxkQlolMkZldmJJU2ZiRkpvaUpHVzBScVdlbFQ2QTZuN0ZuRzhOTk5aWU5LNGdyJTJGNmVOYThRMHZTN0JzVU5OU0JHbUtkQ1RBcUFva2VyMTZDRkhDWlElM0QlM0Q; _scid_r=PicANvZ1ztn4_aJfrY_sMyC8zM7HxaoIaHf5cg; _clsk=1gfh63h%5E1789996213729%5E4%5E0%5Eh.clarity.ms%2Fcollect; bm_mi=D5E9E71E89D6468B6FEF8289CCB68CDC~YAAQVJUjF6DJjZOgAQAAt0sXxAEqDnG7Rjndipot3g/7YTTYPBOvxG3ySNOnIUhm1uG6W92P0DadwxOTf43upLRVVgG71pjcUvmDw+4awDqcdcYTJE6qJZ3jsZgVddQWEfmtXZAd4Uks7GVoR9+1Dmx4F0zpK9hCFTczESWk/TKW4NmfW5jWyoHdJg9U7bubFEwOllNRwiWXAdP1SLjtmITeu5yrOXDJq2r2lRal3WYhCPIEUkPWy3Y/abKqUfStH20zjCBmORPlgoJdzjkjNDfty1y/laiAkxD94NmNh5FZEFool6J7LNHlPi4OuXgmx8wPN6Qt/Yb+Bt5e~1; bm_sv=7E83520F184C72DBF161870CF8E5C44C~YAAQVJUjF6HJjZOgAQAAt0sXxAFozmIazh2pPneF3VwiW8UK0UgM3cYYgu5Cz2xJUGKKZh6H8EmtnF/6SfRE+Uv21ZsXPyGjjnhE4X4nFWXMb1lFwa88gmmpbvIo1BKeXK0q2sRvcoRq17HOGCeFlZ7wso995kkFqUs0kvDoFrtqPMs3guXcZy1Vqsn2e0odg78zYby2WJV8cIWI7+psEa6cHsQn86TrVJyxI793lYKvjY2vGAtr4lzPOhlq8hK6jIMnoSGNhg==~1; ak_bmsc=D474D738568134CEA23BC4F84110DCE5~000000000000000000000000000000~YAAQVJUjF9/jjZOgAQAAKAMYxAGmALYVxp96FIS651z1qzYmfn99LLlbTz/u2TGZcOkE/BeRTibwph/b+3/ZGmDMlUjBguXR2H+OW90OTXg3Sk8402SQH6yoWpSjskQ4WfBI/9HeqBzyIujKRqthrYqV5Ip3SWXBtyh1YhEiLJw9TJavmZ8czGZXiflfqj6yaISmgiZVkoXeqUn8vnAbUJDQ8+OL2RwW6hNjVcqD/7daRIDDaKZu4Bbcdr+c+ougPpsVZ/WqoNxVAbjjiXqTxj5rfCeEb2sp+fu1hx4tlR2Aw/22JJHIMV0e9fN50t8xSIV6M6FZVc5AgKJo8mzz2izjfADvYosI2uu2DmbWAeVxmoFhNVk6FZV4ktkqtRN+iZXiKUjCBZv0WH5Lqoyo+01WjW3W6uYhfgZH7odNUjgbbfgkUTygXz7ABX438OjRYOy9GPVLm5IQAgi4xymc8pao72RBTX1gcNzZQ0ezBnY7V3PIqMW5MTTCF/pXCa42h6O9; ttcsid_CL6D483C77U0SITN6L80=1789995948633::RxeZ539vjhw3N2fsMxda.1.1789996472416.1; storeInfo=mafuae|en|AED; ttcsid=1789995948634::etw8QoO4Om2R9j_BrLyW.1.1789996472416.0::1.264158.9041::545536.7.87.160::612057.102.149; _ga_BWW6C6N1ZH=GS2.1.s1789995946$o1$g1$t1789996563$j50$l0$h0; _uetsid=296498e0b5bd11f1ac8fefb20d3a6f0f; _uetvid=2964d080b5bd11f19276d188aa4fd1a6; bm_sz=51BA1088F2656F2105678680C58F0CBA~YAAQVJUjF4SAjpOgAQAAlAMcxAG+FS/fomSQTCLlDMnetFS4c6exjl0XRvFRO8GzE3UQ125TskSk3zHkyjOhFtwLyL3tHEsPsAEd5EJlybP30ynh616wPqNXE6tYE80ziUZgOiYEN04Gh2A9dZKoxtcv1Yro2naXsOKEDp3/7b/Gqp7wwekSTxsL8i5sYEv1gClbGAVDlKH9kUNHgUdId2EGS3PM6aIDCmwiJ4WYSrCPcjv2nR5uU5mJR117wi1I4sonrNTDuzRXy/PGfcZ6DF2uZb5+F3nJQT/3a5vJcZLN2lMuOa0pgEHQAc05txILiFsl0odzRMvDK1VzBNtB71b8M4OQRHOSZTd1kb8Mqh58bQgFy+KlQBxoHLzxao0Oc8NXXRGvWyZXyclR1+qEU4FG2ddRUdn+iUuH4u3Nv/r1rwzGQzF9F8+YyKh8jnRcPPwxwZwb1GXWyHL0ZO17NNNNBsPQnfkD9E4T0VIv4TkTFI7x3KA=~3421232~3687986; RT="z=1&dm=www.carrefouruae.com&si=ac22fa3f-3642-4925-a2c2-e4aed51e4f34&ss=mub9d9r8&sl=2&tt=49o&obo=1&rl=1"; _abck=AA83C56630C47090BC7FD6AD91BE027F~0~YAAQVJUjF6eAjpOgAQAAfQQcxBDDFA/2Is5vegJIfcajbVNx8LJc+ZO5P201cWCvqVzdoYHLob1Uhvpt3BfDXmHlWXRcUZjkX3v+xWgro8IRWV+cUJZ0H15r0ekg1iynxvhuJq1Ntpj1svukOUd9ftBfoY7qV5WoXmYTMYLm/7NUuDW4OYap02QxTrwlGX247BfkWfmE2H5C7nqCCWiO3jCxvJJvY4CHwBzXsI21tZRE+2Gnn2rBQT2wN/LJHLVeW4WmWdFp4qKnN/iP7yjbdkLwKSpnTZ2Ax0NF/+NzPw6mLX/lXjR8IvuHE+EIUync/e1a/QnuuyM4RZyw1JGEj96nXozKBreTe5Y6fL83A+LaL/rIbnmolFxe222cOPcy0oWV3pqVqxVCWBboJij7Zw52pYnLUXjFwQJNP8fLSxWMOC9lw9bVultaoH71GzcqBDpMwHjWkfKd4cfKqoHbBXDceFfrq06yR+DOjGQYbPV0QC5LvMPwqIWC/a887jOTS19NAGnE644z5sg9ueGinB9ccq9yoffGksgDdouJ6LQSsOhR37ojPWUK3xShNPbvHAm0rwfErNWBgy7W98VTWx5wC2O1yOwTPBUxEo309XcOBhjBdJGIX3frOGDWUdF0tAmUK+lKe0fA7gD/9T+pxLzi4FBr4LxZrxFrxQau8r1ENuhonnNodM/j2HeFfVaPxhjUB3TC5/wJp7FndmqWag1x7gHXBikK2p+0HKiht3H8Meb+5Y0NTv72w1dFret3a+SSY+1P3rhvOYMNEnjJM4h3mWQiXgbeCGitgP7lBTmyp2tqg7H7WH1aP9+VR+tg2jeV+AsRediaI6gknaldtDmCazBLxcU1R6mEq0Qqu3wEE8rWqonMPWtbXUagqL2Aj/8q/1PFhUXl86s0G2eIDWsBhCGxxTY=~-1~-1~-1~AAQAAAAG%2f%2f%2f%2f%2f6mRxulnIrU9MBIYkIXAAjX0KwGNs+c+GWTIg6z46ZTlezNS9U9c+BBjaavJNwjYrqIaR0PpTh60569hU6UXMLgobK2sstv1OoXL6n2QFtsYliHlbh+hhhEf9t9FDDKM2uVT%2fs8%3d~-1',
            'currency':'AED',
            'emiratecode':'DUBAI',
            'env':'prod',
            'hashedemail':'anonymous',
            'lang':'en',
            'langcode':'en',
            'latitude':'25.2171003',
            'longitude':'55.3613635',
            'mw_sellerflex_enabled':'true',
            'newrelic':'eyJ2IjpbMCwxXSwiZCI6eyJ0eSI6IkJyb3dzZXIiLCJhYyI6IjMzNTU3MjAiLCJhcCI6IjExMzQ2MDE0NDMiLCJpZCI6ImVjMTZjZTNlZDNhMTU2ZTYiLCJ0ciI6ImIyYjEyYzdmOGU3OWEzZWY3ZjBhMWQ4NTFmYjY0NGZiIiwidGkiOjE3ODk5OTY1NjYxNjR9fQ==',
            'posinfo':'nonfood=099_Zone01,BULK=072_Zone01,food=072_Zone01,QCOMM=072_Zone01,express=003_Zone01,QELEC=003_Zone01,QMKP=F01_Zone04,QMKP=F04_Zone01',
            'posinfo2':'nonfood=099_Zone01,BULK=072_Zone01,food=072_Zone01,QCOMM=072_Zone01,express=003_Zone01,QELEC=003_Zone01,QMKP=F01_Zone04|F04_Zone01',
            'priority':'u=1, i',
            'producttype':'ANY',
            'referer':'https://www.carrefouruae.com/mafuae/en',
            'sec-ch-ua':'"Microsoft Edge";v="153", "Not_A Brand";v="8", "Chromium";v="153"',
            'sec-ch-ua-mobile':'?0',
            'sec-ch-ua-platform':'"Windows"',
            'sec-fetch-dest':'empty',
            'sec-fetch-mode':'cors',
            'sec-fetch-site':'same-origin',
            'servicetypes':'SLOTTED|DEFAULT|MKP_GLOBAL|QMKP|QELEC|DIGITAL',
            'storeid':'mafuae',
            'traceparent':'00-b2b12c7f8e79a3ef7f0a1d851fb644fb-ec16ce3ed3a156e6-01',
            'tracestate':'3355720@nr=0-1-3355720-1134601443-ec16ce3ed3a156e6----1789996566164',
            'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/153.0.0.0 Safari/537.36 Edg/153.0.0.0',
            'userid':'anonymous',
            'x-maf-account':'carrefour',
            'x-maf-env':'prod',
            'x-maf-revamp':'true',
            'x-maf-tenant':'mafretail',
            'x-requested-with':'XMLHttpRequest'
            }
        url="https://www.carrefouruae.com/api/v1/menu?lang=en&latitude=25.2171003&longitude=55.3613635"
        yield scrapy.Request(url, headers = headers, callback=self.parse)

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