import re
import chompjs
import scrapy
from scrapy.exceptions import CloseSpider

from ...items import DailyItem
from ...database.db import get_connection_pldb
from ...database.site_config import get_site_config, get_conversion_rate


class RetailerDailySpider(scrapy.Spider):
    name = "CFKE_daily"
    # headers = CfkeProductsSpider.headers



    headers={'accept':'application/json',
        'accept-language':'en-US,en;q=0.9',
        'access-control-allow-credentials':'true',
        'appflavour':'carrefour',
        'appid':'Reactweb',
        'channel':'c4online',
        'content-type':'application/json; charset=utf-8',
        'cookie':'cart_api=v2; AKA_A2=A; maf-session-id=9C679DFB-B6D9-4F1D-83F6-5A325F010B84; selectedTabData={"selectedTabId":"93","productType":"ANY","serviceTypes":"SLOTTED|DEFAULT|MKP_GLOBAL","pagePath":"homepage-standard-ken-2025","pageType":"Homepage","pageId":"4122","pageUid":"Scheduled-new-kenya"}; posInfo=express=KE4_Zone01,food=684_Zone01,nonfood=681_Zone01; tabInfo=SLOTTED|DEFAULT|MKP_GLOBAL#ANY,EXPRESS|QELEC|QMKP#ANY; mafken-preferred-delivery-area=Westlands - Nairobi; device-id=96b1c72c85817d143216a2807dc202fd; _uetsid=91a991c0c18511f19b0be723574a0309; _uetvid=91a9b900c18511f1af3e351f415a8355; _clck=1pfyo1h%5E2%5Ega2%5E0%5E2470; gtoken=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IjI1NmI4NjFjNDc1MzljZWZiNjg5NTY0YTdjYTc2NmVkIn0.eyJpc3MiOiJodHRwczovL2F1dGgtbWFuYWdlci5tYWZyc2VydmljZXMuY29tIiwic3ViIjoiZ3Vlc3R8YjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJhdWQiOiJ1cm46bWFmOnJlc291cmNlOnBsYXRmb3JtIiwidWlkIjoiYjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJqdGkiOiJjMjZlMjExNC1kZjE4LTRmNjMtYWE2OC0wMjljMjg1ODcxOTIiLCJpYXQiOjE3OTEyOTE0ODQsImV4cCI6MTc5MTI5NTA4NH0.GfPc_Ua095h7snUSzU7Bd58gJ5n26mIqYUEXKlp659LYSOmkRVsihdw_J0Zq2wuN7Y2lXCbQlN_gKqnx11Hdt1QEukx83sKcqvJbcwvmh8qfjRQnuvNOK9pq0vu7XnfyEvM7Gs1xPGchBBB21cxp26zrmrBFczW96fu5b81WZhUNHJWGl4YaNgRAvFP-GiW7QxCm6ZXAU-sn0bgmnA9vQwLbpZqNQrzrr-iA4hJhRFrHcS1CawmKaFCdfmpTS9T2QsZavAA2viiN6PcVKmjmWP6AuvoCgCGs1KdCxsAs1hLB0gC_i0wg8BVN5JaT7rPGgfZ4U9BUzhgkjAOy7b5jJQ; guid=b22706f500e7d66dfa73b4a88e6b11ac; JSESSIONID=684D321F2220F43CE2160AA4AF7287F5; _clsk=1qbscv3%5E1791291485943%5E1%5E0%5Et.clarity.ms%2Fcollect; storeInfo=mafken|en|KES; future-express-delivery=false; RT="z=1&dm=www.carrefour.ke&si=74fdefb8-dbd5-4565-bf90-4028d1ae9d87&ss=muwop65w&sl=1&tt=1kj&rl=1"; _abck=2B9390DA2E7A615DE0794A02AF5C6699~0~YAAQTJUjFyoxofOgAQAAnbtPERAg5+TmrREE60nyFbg+eRN3vjFJO5V6bQX7RRNgJXdPfviuYXFOVR2kKzOvCGMALpNVf1shQNyawn3UL5BYoj0VL/E7v/PmtoyUisdFapMfprD+weSPckPWVVZzf5/ZDDsp+NjNO/kqNmbM7MCMPIJLMot5D1Q9YvhcyBbbYQdssfaCxxX25Xo7ydw7SR72MOnIfXfCqp9WcmbvzgQSZn67TNsY8t2CkcorVPgY5gRiz7eKlL8unnjwK1v9hecs4bXlm0RpYUUaK/ahChbjkGPhDicncG4h/4VrSmXdUfxQfEHPByJbcRaSeo7bZO7U9gLrmePzjo6r3KXa/5FFYcAOubxltDezX+5jnYrzxR4DLAu97cMIl8Y+MeojXTc6kcxrEaqDNdTJ5jh4rtNqKFBUkDkSFZDL/vMKcVZhN0nT7T5BEfcriRce9MIaruAlWO1uEFYYfELHYC9RwySX8WyNkFVq6/j283dSMRLtLy7XI5mvN9jprdxzWqJHytY1fWzUC1fTWHppY7WXLFIobjTd4nx1yj92HCHZnlgcVU8dXwOE/TfwMjwhfFNyPAYpsUsvxKIFdPYLQW4VhquVichsi6I/YxLW/hdK+TrPN7mq8/QUL3hiAs/cz9KEOmP4IlSiw4gJUEw4N/XnlYK5oq/9rjI5Roo=~-1~-1~-1~AAQAAAAG%2f%2f%2f%2f%2f6qM2A6Cpy2+Q4xLbCgGmwPvsipWU3BvhOLgc0AJ8iTlFJ6XkhoV%2fWvzuF0x9eO7S4NCR88bHJzM7HEHEMtRjXGA3XpTpeYdit4x%2f98VsORBRJNDO4g2eKhwhWGUC9ADHTojQYk%3d~-1; bm_sz=A9E72E1E90F11167D170E08194DAE3B5~YAAQTJUjFysxofOgAQAAnbtPEQH+IMlrCJjb9vyDODckxuHreSiMuvc6vHdhkgGUKCm/puX1E3jsb+yr2OQEQ+hyDben0pqaPb02p2JAE4llgbDoiWOKu+PObsEZQAH35TUzG8kvSTvwtWybnY6H20aoq3A7YQc3GK0YK/6QjVdGm/IrqvGWyrYuGSeivYCNpA7AjakPxppBGxM/ShrE6+pD8LMnahz/TIYPQiLxTs01J6yXH7BjiZpCvvEIIeie/s0vqmsZa4rzcYGU7dNtFE5TT4AFDfVlpyZZHYVMzHczikM1VWtWU+5a9kn1aKhFRC7K6RSiVfpQNUEEI4QeSyuBPLNXHgGAQkfOohfwUcSUV43Ac0ybF7PqT1kLQX96EgkMPPsuhUdrXo7dvXlujAFelTy/r+e4M6TXclACVMgWV/M=~4473411~3224629; ak_bmsc=30B1F6EB5D9C5831D5D86F875528BF2D~000000000000000000000000000000~YAAQTJUjFzgxofOgAQAA+7tPEQFOaGqyUnqQhhAflB+dUYO+6suE5qOKEUp4XsSK2qaCxHtrERYGjEjD8U3sKmTU2Kv37nYEUhLD+BdqaGqjq+/2IC0KKpB7xg0Z/j+AByL2rHuhddLxM3Hqq1hAbORIooXSlcIk2aLbNHPVILogToUec93e1ZhPr82ojafzkut88IiSthvNzHoAoUCfZqvKNKvYaLwg/A6TegieRDkibLu1sZqEDyJOS0fNoYGuEv9WXNj5PgAQeOkqkruuzxvyoh7GgM/lW1NkJVT8PZNIe6H1nLEJr4wDzlK1kz8JAS3Bu5ALCjtbCwVlPQMvTmz0CgysM4f0YYt2KvldsYcl9PFyxA7spebQWSDqC3yvNkDWzg1XNnxDJxq1pMobtEve/qw9ruv81PKSPznxb/5HDo/V9sOlkNGI6N+D+76Qf7vy7ltRW/Z8N8p2iIQ1lEp0yXr4CVzBUZZEJ+yKmB5M5MMWhT8=; bm_mi=6BE5BC066032FDC11166F6E093D04318~YAAQTJUjFzkxofOgAQAA+7tPEQFtYRZa6XTQvwSL5OLWagBlS8g6aq+czV8QZoVMvoG9brK4dqca6C5IT/SFDHfph9Zk35V/WJGOvkxG/EUJ5e3pCLCZhci7KDJiG5DKaZOC9qCkYHCZAk5FI8znBlnMZzEX594GGJHJPCSrOjq9xbIGs3h1HrdVLWTufUSReTY4BNQLa20l0Kus237YMQ1mo9/5EU6qPdNuq0zQptad5XiX7IzSB98jJlZ00zrEQNUTwK+hgjqN8biAA6JkoIemCREsv4dWFZZzmsx635AObwBPNQiY/myyh5J2SXCqwVZqLSYArZDMpgfD~1; bm_sv=346FAD54F5E88DC6F027C27FF67B047F~YAAQTJUjFzoxofOgAQAA+7tPEQEZM/+OTdCB1dRvJBXIbKR1G/2sn9FkMCB1qiBlPQWX9lh48u7FaQNrBgyvslKBUJHsYqKM0dJZUli4zBy5R/5yjq8f1vUYNeikSEeD9fFNU0mFymsX3M+wIXWZs/6SHPAVfbmZlnDdDMcTlivbay6WF6RQ6g6FYRu4I6uK5E+ngI/jrWg2HfPpEpPJ57XsL1vBRJR5BBSEpGCMi0RiSJ/jvgSNexorKp7Q2MXlJd1GCLM6uQ==~1',
        'currency':'KES',
        'env':'prod',
        'hashedemail':'anonymous',
        'lang':'en',
        'langcode':'en',
        'latitude':'-1.2672236834605626',
        'longitude':'36.810586556760555',
        'mw_sellerflex_enabled':'false',
        'newrelic':'eyJ2IjpbMCwxXSwiZCI6eyJ0eSI6IkJyb3dzZXIiLCJhYyI6IjMzNTU3MjAiLCJhcCI6IjExMzQ1NDE1MTEiLCJpZCI6ImM0NDJlM2FkODJlMDQyZjUiLCJ0ciI6Ijk5ZTBlNmE2YzllYzQ2OTJmYmI4ZTFlNjQzYzNjMDgxIiwidGkiOjE3OTEyOTE4MDA4MjR9fQ==',
        'posinfo':'express=KE4_Zone01,food=684_Zone01,nonfood=681_Zone01',
        'priority':'u=1, i',
        'producttype':'ANY',
        'referer':'https://www.carrefour.ke/mafken/en',
        'sec-ch-ua':'"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'servicetypes':'SLOTTED|DEFAULT|MKP_GLOBAL',
        'storeid':'mafken',
        'traceparent':'00-99e0e6a6c9ec4692fbb8e1e643c3c081-c442e3ad82e042f5-01',
        'tracestate':'3355720@nr=0-1-3355720-1134541511-c442e3ad82e042f5----1791291800824',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36',
        'userid':'anonymous',
        'x-maf-account':'carrefour',
        'x-maf-env':'prod',
        'x-maf-revamp':'true',
        'x-maf-tenant':'mafretail',
        'x-requested-with':'XMLHttpRequest'}

    # Only the daily pipeline runs for this spider (the products pipeline is skipped).
    # Project package name is taken from this module's path, so nothing to edit.
    custom_settings = {
        "ITEM_PIPELINES": {f"{__name__.split('.')[0]}.pipelines.RetailerDailyPipeline": 300},
                "FEED_EXPORT_ENCODING": "utf-8",
        # "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "ZYTE_API_KEY": "ef9eec76a1304f0b850ecb48b79afc8e",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    
    }

    PRODUCT_TABLE = "Product_Update"
    HISTORY_TABLE = "ProductPrice_Update"
    MAX_PRICE_DIFF_PERCENT = 1000     # skip if price changed by 1000% or more

    async def start(self):
        print("######## START REQUESTS ########")

        site_id = 691
        site = get_site_config(site_id)
        site_code = site["site_code"]
        usdequal = float(get_conversion_rate(site_code))

        connection = get_connection_pldb()
        cursor = connection.cursor()

        sql = f"""
            SELECT pu.id, pu.ProductURL, pu.PriceRange
            FROM {self.PRODUCT_TABLE} pu WITH (NOLOCK)
            WHERE pu.retailerid = ?
              AND pu.ProductURL IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM {self.HISTORY_TABLE} pp WITH (NOLOCK)
                  WHERE pp.ProductId = pu.id
                    AND pp.RecordDate >= DATEADD(WEEK, DATEDIFF(WEEK, 0, GETDATE()), 0)
              )
            ORDER BY pu.RecordDate DESC
        """
        rows = cursor.execute(sql, site_id).fetchall()
        cursor.close()
        connection.close()
        print("TOTAL PRODUCT URLS:", len(rows))

        for row in rows:
            print("REQUESTING id:", row.id, row.ProductURL)
            yield scrapy.Request(
                url=row.ProductURL,
                headers=self.headers,
                callback=self.product_parse,
                meta={
                    "pid": row.id,
                    "old_price": row.PriceRange,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                },
                dont_filter=True,
            )

    def product_parse(self, response):
        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
        print("======================================")

        pid = response.meta["pid"]
        old_price = response.meta["old_price"]
        usdequal = response.meta["usdequal"]
        html = response.text

        if not html:
            return
        if "Access Denied" in html:
            self.logger.error("Website blocked us")
            raise CloseSpider("blocked")

        # ---- out of stock -> availability 2 --------------------------------
        if "https://schema.org/OutOfStock" in html:
            item = DailyItem()
            item["pid"] = pid
            item["kind"] = "availability"
            item["avail"] = 2
            item["rate"] = usdequal
            yield item
            return

        # ---- current price: Next.js data first, regex fallback --------------
        price1 = ""
        try:
            raw = response.xpath('.//script[contains(text(), "dangerouslySetInnerHTML")][3]/text()').get()
            js_array = raw.replace('self.__next_f.push(', '').rstrip(')')
            outer = chompjs.parse_js_object(js_array)
            final_data = chompjs.parse_js_object(outer[1].split(':', 1)[1])
            target = final_data[1][3]['children'][3]['children']
            price1 = str(target[2][3]['additionalAttributes'].get('price') or "")
        except Exception as e:
            self.logger.warning("No Next.js data for id=%s (%s), using regex", pid, e)
        if not price1:
            m = re.search(r'"price":"(.*?)"', html, re.S)
            price1 = m.group(1) if m else ""
        print("price:", price1)

        gen_price = re.sub(r"[^0-9.\-]", "", price1)
        try:
            usd_price = round(usdequal * float(gen_price), 2)
        except ValueError:
            usd_price = 0

        # ---- regular ("was") price -------------------------------------------
        reg_price = reg_usd = None
        was = re.search(
            r'<div class="text-md leading-5 font-regular ml-2xs text-gray-600 line-through">'
            r'KES<!-- --> <!-- -->([\d]+.[\d]+)', html, re.I)
        if was:
            reg_price = re.sub(r"[^0-9.\-]", "", was.group(1))
            reg_usd = round(usdequal * float(reg_price), 2)

        # ---- no price -> availability 3 ----------------------------------------
        if not gen_price or usd_price == 0:
            item = DailyItem()
            item["pid"] = pid
            item["kind"] = "availability"
            item["avail"] = 3
            item["rate"] = usdequal
            yield item
            return

        # ---- price-jump check ----------------------------------------------------
        new_f = float(gen_price)
        diff = abs(round((round(float(old_price or 0), 2) - new_f) / new_f * 100))
        if diff >= self.MAX_PRICE_DIFF_PERCENT:
            self.logger.warning("Price jump too high id=%s old=%s new=%s", pid, old_price, new_f)
            return

        item = DailyItem()
        item["pid"] = pid
        item["kind"] = "price"
        item["rate"] = usdequal
        item["gen_price"] = gen_price
        item["usd_price"] = usd_price
        item["reg_price"] = reg_price
        item["reg_usd"] = reg_usd
        yield item