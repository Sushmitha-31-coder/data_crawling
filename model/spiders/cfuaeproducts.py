import scrapy
import json
import re
import chompjs
from ..items import ProductItem
import sys
import pyodbc
import re

from ..database import site_config
from ..database.db import get_connection
from ..database.site_config import get_site_config
from ..database.site_config import get_conversion_rate


class CfuaeproductsSpider(scrapy.Spider):
    name = "cfuaeproducts"
    allowed_domains = ["www.carrefouruae.com"]
    start_urls = ["https://www.carrefouruae.com/mafuae/en/c/F1650000"]
    domain = "https://www.carrefouruae.com"

    headers = {
           'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'accept-language':'en-US,en;q=0.9',
            'cookie':'cart_api=v2; _gcl_au=1.1.11919551.1790059029; __spdt=2afa96568e9c4a2291c63ff3e34f3460; _fbp=fb.1.1790059029441.945201478461486632.AQYCAQMC; _ga=GA1.1.2043925027.1790059029; nt_page_init_referrer=NeotagEncrypt%3AU2FsdGVkX1%2FBZxdjkYoXRcTiLJmXpq39oFE88ELoz0g%3D; nt_page_init_referring_domain=NeotagEncrypt%3AU2FsdGVkX1%2BnHknsrUiu8UYNZcxP1KREbwBe6H%2BAqv8%3D; _scid=OiE92lMP_m0wOEvjGX8nqTI2-WInEm7H; _tt_enable_cookie=1; _ttp=01M33XABP9RYR99FJD4TXZE8RF_.tt.1.1790059032265; posInfo=nonfood=099_Zone01,BULK=072_Zone01,food=072_Zone01,QCOMM=072_Zone01,express=003_Zone01,QELEC=003_Zone01,QMKP=F04_Zone01,QMKP=F01_Zone04; cto_bundle=Jo1fYV80N0lKVVklMkZFU1VLSk9NV0lKcnljdFR6b2NqJTJGajIxTyUyRnVrMktjYlluaTc3S3MlMkZGenpaOWdRSGFRa21BV1Jrdkl3b2l5WXhGS2t4a2hHVjVQcHNYZFcxZ3JzZGQ3bTRGJTJCT2loZEdRZkllS1h2QXpZNVRmbUV4NkVJVVliWkNoNmN6ZmpuSFQ3ZGVXakx1QnF3TVNmNkRnJTNEJTNE; maf-session-id=F025D12E-8A64-48A1-8821-168619EC4271; storeInfo=mafuae|en|AED; AKA_A2=A; bm_so=30AEAA9C23D278BB55E17B837385BC564FF5B50A3572C033DF767836E56CC794~YAAQTJUjFxkYadShAQAARYRV4wlwQXtk4c84ub1bSVlmqMhPWsxOSeYbGtRxpa4/yJOxeyI9C2e2y9J7eF+8PYy/x4FnfZxfJRCEOnMz7GlQw/N1N0KtLzp51xIZACMCfpYCdX27stn4auMqeGuus78gzMP3G0HNHcNJXZaaRHTb7tB4ez84Kia/8yh9H6qhl+bMnGq1TDjyiujBrLp9CYuQqW0BYPsmNeGR5BCzZmB7qVk9INAIQkUB8923/dbCymCzvhXNR4Vvy6yFCjzDybzw3JO7jgXKN/ybLFicyQ2PvdtYlROyN307MCyI6Qpd99Aw3KHYnR8x3qrmVNRalN4QmPhbH9h+hQ/YVNWmlY6/ZNrQ926pJB9XIid9UrO2EVaXzmbUndJADuwapa5tkxczsUiIqwrnM56OQDVUquUSZugFI46wIVdT5T2G1HZF47xvhEROsiFc2gc78qI7RcsLSUbjFrg1mqbVPdVG46EavA==~3; bm_sz=D0956C0EDACF2C07AC8C69443244DE72~YAAQTJUjFxoYadShAQAARYRV4wGb++4F7+tZlsAo2vXfcP40nQ5wa2MH7tqqUS3EdF30d1KWkDUgmBxNNzw3KZRiq0APjG+vkGF7KZuacBrxUdu1oC7abDQUBx5QjFKBCptqYx71dHvdu+l3ypAuiFCn1h0cfKsXFhCs/R9YKP9Rwj5WXmnC6kOFbr9yDNQFpcH8Kq+Pgxybb5uFhkWiP2vI1/7GL8oW+V3oebn0WadFI/uQRttamM83vMnGUa6SUJh7BVUyCdKfXw2zjqvZhTDFJOCqk8HQ2X4lDmItVwac0zhLSlZvmm1EH0mYl22WM4CdGaPlHfSEnoqwNILMe3zI53vd/3y3MRdEj1vfTI6nbHLnkiso9N3NXB/xZ0r1pD/xFE6C9xykxXJ4HSH3YJOLff4o~3289655~3163193; emirate-code=DUBAI; selectedTabData={"selectedTabId":"80","productType":"ANY","serviceTypes":"SLOTTED|DEFAULT|MKP_GLOBAL|QMKP|QELEC|DIGITAL","pagePath":"New_homepage_standard_June_2025","pageType":"Homepage","pageId":"4044","pageUid":"Scheduled"}; tabInfo=SLOTTED|DEFAULT|MKP_GLOBAL|QMKP|QELEC|DIGITAL#ANY,EXPRESS|QELEC|QMKP|DIGITAL#ANY,QCOMM|DIGITAL#ANY,BULK#ANY; posInfo2=nonfood=099_Zone01,BULK=072_Zone01,food=072_Zone01,QCOMM=072_Zone01,express=003_Zone01,QELEC=003_Zone01,QMKP=F04_Zone01|F01_Zone04; mafuae-preferred-delivery-area=DubaiFestivalCity-Dubai; common.mw_sellerflex.enabled=true; ak_bmsc=C2851627A5DF766B276D616E92133482~000000000000000000000000000000~YAAQTJUjF3sYadShAQAA64hV4wHi/gxdiSZxx+uot9Dy97xWbC1HsI5pk+pQYbeMPzEsNcKedzCdMDeOww+dG4LiCDqivp/bYiQCv46srvGX2lTyC+PKArUcVxY6kH/waY8uDiWYqPkjLCMCBRYopOQUEKlexMCm+LKorVTnN8ReZhlLrTtbg8GSh0fZciHFel2APDLpLKpMuUu6e7iRTSurKjLcoZ3bzqW9T9dMxXgJ0UrhTyLzCUjySy3ihKHUoKe4A7tvOgDwlp9R2uW//0G6LzCm3irYiuBr/93vrEPTLvWzmaQagwVrZTKz29xiuJQafzcOaYCAYs1mHpZBAJmz4oFRNpSuECrEf3NCO10yRnjSyEf2I4EwVtUxNLyhNCAXp0dcq8d2zIvjgJ5M137qwWfltTElweosYu3l31kMftwFxnGw2mefhgq8PxONgMOmD7uWilO4; neo_sc=NeotagEncrypt%3AU2FsdGVkX19fCgTcuU7MWf6xw02NInsmFx0pDlhDI0s%3D; nt_user_id=NeotagEncrypt%3AU2FsdGVkX1%2BxqlTPx5vWayLCs0a9kI29xfbypVdasDk%3D; nt_trait=NeotagEncrypt%3AU2FsdGVkX19hDElPRWaN1xTQARgZCbZSTgGF4vmBGUU%3D; nt_group_id=NeotagEncrypt%3AU2FsdGVkX19uSRdJUCxHcSvjKe8JqgwC4jabwi0nprE%3D; nt_group_trait=NeotagEncrypt%3AU2FsdGVkX1%2FU3qHENp8a6gypfARu9FC4iX8WPDz2IEE%3D; nt_anonymous_id=NeotagEncrypt%3AU2FsdGVkX19GODXakN1HhlPxQOB9hYJ%2FTfvo79mY4atGgTIgvGLQ%2Fg3%2BRpc%2FA269ydRYB7MXtN3v34bJi8mTkg%3D%3D; neo_session=NeotagEncrypt%3AU2FsdGVkX19sgjweqPj8SPkumpfTCUl02UqKAXBLLQcdQRWLtKot3dQTc9ppM9frJtvoc3rDYKkjQMY7hnbBBFYZ5vPH2Fjhvz%2BfoTMnu3zBwJNgNStuE%2Fjm3ZKDr6gAlG7NbwJ4WRA9gqSms%2BLBDA%3D%3D; device-id=96b1c72c85817d143216a2807dc202fd; _uetsid=511a4520e19211f196b3ab57e00b4245; _uetvid=09825210b65011f1a4aef5adfc3372ba; _abck=AB458523901646236412CBD8EB876CEB~0~YAAQTJUjF70YadShAQAAQoxV4xAlThkw58PLPuaSWIlf6mz0TuMzPKxuPTVbe8mVRZiSLlZd4M1RH768oFwvnA7O/hi20pZVBGg4FG8Pc7Xuwk3y24ZSIir5muHAVlgXKj5W1ALkXW3O/rIoQB/qNPXrE5sAf20SdaqeyJO6X0fl4yDHW5hpUEZzP6CLaSCU7hW4XE2wm6J8sznFCd0QCGjeNNhe8ZTurNSy3ZWAi8x7ggWI3IGT4dQz2DyEsb8pL3VNxVeWRwYZGUbHPwG2AbL9xMy3TRzOKfvAXSsFKnDhy8DC+Hk3JXv3DxHT1EYrstfavPKTXkhSkl5J3YaBdnSyPJPByzb2fCs4J2qChB9vbh0yPr4G6cp7zor8BwHzxdw0XlBamThhYh8EXCfRfSFyNq3LhkayrMMAe5Q6jmBDyTJ6Gr7FAn+gKaDeDvMFGtc5Ur0cFtxYnW13Ku5XTvMQZ3dDxmjhxhzQ0lfTgidP4H2y0vFbxyzINAt4EpL7abMZHHysBGUwYkzYvTXjHe8Rn9PjOHLP0DwYAFYyEx+U4898myKTWZUrj+eaNf3R4Z1l2kbx/euIURzBHIpdx+pTNKxmZyWF+JuPOnVPXs89axQuQ7jo8sVupS0EQkMga5fd5iqxnRd+6IlTPwogsgYzBlgMf9ztXhqV9q0PMkprACu++hmFecd7PV+65JQuK1Nd9JMIoEm8hr+bg1/0Q0eKEncEKIhJBVAPUzIQhG+KOFVmTRZnnuEcEyMLkEonw0/QL0O4JGi9JXOc8LmqWoEI/+1X9p5DomXmOIdwuOq+J6y4PZM7Kllw7APqUMOH7e7OtRqthSTpQXGeepDEvZheAjFHQHzQFA7Cz8Rdgi77LQMXZbEiL9HE3tRaVSPAYaLQ+QVQv9aTWv/9EPp9x0uHkpffHR7r6sY0U2OjCp929QLjohXyI5DW76C/ATLGLbjiuRwB1htJVVIhKO80BN0ggBScBDMnW1HDlsRkkWswmOufao6lMm6D+zwJqYCU9/utMmjE5iPn7F7MzdAgJEoPjiQ3V1qTmTtq~-1~-1~-1~AAQAAAAG%2f%2f%2f%2f%2f0owvMsiJdsk2198FZxhFJ9sPTJGRJRIb0kE7aDBjShS6czOLZzPLIa0JyL+PfF9T7Tp98fZnVqwEwKnz8AaKhDgE3QS%2fyY4nBVr~-1; _clck=4g3jai%5E2%5Egb7%5E0%5E2456; gtoken=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IjI1NmI4NjFjNDc1MzljZWZiNjg5NTY0YTdjYTc2NmVkIn0.eyJpc3MiOiJodHRwczovL2F1dGgtbWFuYWdlci5tYWZyc2VydmljZXMuY29tIiwic3ViIjoiZ3Vlc3R8YjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJhdWQiOiJ1cm46bWFmOnJlc291cmNlOnBsYXRmb3JtIiwidWlkIjoiYjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJqdGkiOiJlMDU0YjZjMy0zN2YyLTQxOGEtOTBkYS0wMzk1OGQ5YzI3YWMiLCJpYXQiOjE3OTQ4MTUzOTYsImV4cCI6MTc5NDgxODk5Nn0.ZwVHwr1F4zClr-HsXSGYHUticI1QLVZFHhO8u9-WWFcMBqzH6nS_COcMr5bD4A8AGJXR49_Y6Y8YQoAeRl7ybtqDs_AQRA-9-WL2Z1fLGPOLXoOEhlc4j6HQO8nGU9amFFET4YQM-tuc6IKQAsswwkD_mrYvLhZyMIPozOooxBFbryVAIvQa6Yeh27ByauNsV32kS4uESt2Uq3q8edyzuCLOxgfPe8yQtpHsz30zUvZzNyrvPaEtxdUBLiV2oJ4Ky3qSxlqOoSoLmJnvSNcIsl0Joa65KfxpGwp8D7YAm-V2ThFziK7hObo1wDCsnhNpLmf7HcxMh3InCnNX9Moejg; guid=b22706f500e7d66dfa73b4a88e6b11ac; JSESSIONID=19A97592D6A3FD90A48D18A9DF8DA6E0; _scid_r=TKE92lMP_m0wOEvjGX8nqTI2-WInEm7H1Gc08A; bm_lso=30AEAA9C23D278BB55E17B837385BC564FF5B50A3572C033DF767836E56CC794~YAAQTJUjFxkYadShAQAARYRV4wlwQXtk4c84ub1bSVlmqMhPWsxOSeYbGtRxpa4/yJOxeyI9C2e2y9J7eF+8PYy/x4FnfZxfJRCEOnMz7GlQw/N1N0KtLzp51xIZACMCfpYCdX27stn4auMqeGuus78gzMP3G0HNHcNJXZaaRHTb7tB4ez84Kia/8yh9H6qhl+bMnGq1TDjyiujBrLp9CYuQqW0BYPsmNeGR5BCzZmB7qVk9INAIQkUB8923/dbCymCzvhXNR4Vvy6yFCjzDybzw3JO7jgXKN/ybLFicyQ2PvdtYlROyN307MCyI6Qpd99Aw3KHYnR8x3qrmVNRalN4QmPhbH9h+hQ/YVNWmlY6/ZNrQ926pJB9XIid9UrO2EVaXzmbUndJADuwapa5tkxczsUiIqwrnM56OQDVUquUSZugFI46wIVdT5T2G1HZF47xvhEROsiFc2gc78qI7RcsLSUbjFrg1mqbVPdVG46EavA==~3~1794815398004; _clsk=19jgxdc%5E1794815398424%5E1%5E1%5Eo.clarity.ms%2Fcollect; _sctr=1%7C1794767400000; _ga_BWW6C6N1ZH=GS2.1.s1794815396$o17$g0$t1794815401$j55$l0$h0; bm_sv=0A619F155A552089D3698111E8914C79~YAAQTJUjF+cZadShAQAAwJ9V4wETYkOl6mg0uQg/I34Xh3j327Ht4IqZhgVAw9QpBHpRXB8Nxq3yXCnbbelkXh2pe2ANKf364t1wxYtIUnh7PouIUPHVIpKvnCEve67+/17L5DNuCBgkkTBZ3Xi27v8f1BnBG1jZXOul+qKE+IgjkhmRKq8Qb4zLz5AL+OoXKmLszeb4tjMR3tcto8VJOtvi8fQw1LIgynri3bQOwV2o6Sn9SRP54lnBn7TxPbDTulRwpqYa~1; bm_s=YAAQTJUjF+AaadShAQAA/rVV4wYopxm87xnyBSTSdkkhOhYW62ytYvSUJIjzbYfT3fGVggOHS2uBo33glM+4O/mC+XhlvEFk0wm/sjYIblVdc/Fl1EQHjxEBfRejROGzNGhGWR5Y65zg5svb67Ag1jOHpNITydqQCUYo8PhUCNV2Auhkk0GQWTIslgfJ9XtKQAQmupRK8VRK3tk/8+KrzPSIELFU8zDwFdzSkmQJCM1qEZq1a+AGEYtAgGuo5m02JqKh5a3bMzPm0TZho0gWYhbUV8OyHbEyJvUJFJEtrZgBi+O9uczS6iKoUIHSx/lU0Lc2gb9YUk6EJHnwKEq2mBiwvze+6NufDgoASpQPtNJ7pfRzPM3KkdV26kbxqukpSVnnvx0N9stxSgnagSJ+6XbmgZupTHRVZX6aRPsOWDx4yuk3f+Z9kNDTuyqNgVgri17xz2voZCWxsQz9DqRB32S7WtnIy8SA6gAuF0Fyteb9t0ju3EJ4np1tWJrVL4wqYbEs9S/+0mDUuSk6MyX3Ka/DXX8F12s2pLLbEDZuIz4+utdJxovvsWs/WWvkrEzQO0Tf7Bn9cI1mNLJxr0AvVnPqioCXtlm505UKOYoNV1m0tTgjPc24d2C/MyiI47ZG2oTZhSOarAKMtqt9Q8n7I8j15XWYZ2qX52Set0xpn5glHWx0LuZ+7JTkVbs5mvm5mw5QvgF7K0JvJG37rRg/V/9mZDPV1HHhaj40bIAeTArnUXI2Rhl5LxPq/AQCaHOSbaPjE3KYmYjf9ISvuyzzaso4u8S5k0pWU3bW58H6VxCU7cVGo5s50IDd/ZQ279GFx23EmnRnOdWSKPlma6CPcebEu5Zx7cBkCfd1ufShqTir5RDfOGjr34irEh+IKC462KDOUppdax0grEoQB8VhxxSeoPDdOKCLwDEc0pPa0EYrXAxjnLasMxmCwBGEzUvFUfEKO5zuRQ/8TgTKM3+RW+mPT1XKgAWv2xTMDNrhqgoE5kv8lXzSuezMemJGj+1fd6EcSXBKkyS42fP9bM47GkW2+CzX+SaJsoeui3Ib83iqlWo+j6hk44Bv9Z3jUmpkdiz6pOL6VsjZ; ttcsid=1794815397964::AUsf8me3qukLC7KW6gC9.4.1794815408003.0::1.-4030.0::0.0.0.0::0.0.0; ttcsid_CL6D483C77U0SITN6L80=1794815397963::-SB_xYHKYKI7N5FQWZAT.12.1794815408005.1; RT="z=1&dm=www.carrefouruae.com&si=dc82d41b-38a9-45ee-8ead-e2f2bbfcefe6&ss=mwiyqt8u&sl=1&tt=33d&rl=1&ld=33e&ul=16q3"; future-express-delivery=false',
            'priority':'u=0, i',
            'sec-ch-ua':'"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
            'sec-ch-ua-mobile':'?0',
            'sec-ch-ua-platform':'"Windows"',
            'sec-fetch-dest':'document',
            'sec-fetch-mode':'navigate',
            'sec-fetch-site':'none',
            'sec-fetch-user':'?1',
            'upgrade-insecure-requests':'1',
            'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36'
            }
    
    # custom_settings = {
    #     "DOWNLOAD_DELAY": 1,
    #     "CONCURRENT_REQUESTS": 1,
    #     "COOKIES_ENABLED": True,
    #     # "USER_AGENT": headers["user-agent"],
    #     "FEED_EXPORT_ENCODING": "utf-8",
    #     "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
    #     # "ZYTE_API_KEY" : "4aedf7271b094e2eba18ba9c2ab87eda",
    #     "DOWNLOADER_MIDDLEWARES": {
    #         "model.middlewares.ModelDownloaderMiddleware": 543,
    #     },
    # }
    
    # handle_httpstatus_list = [429, 403, 503] 

    async def start(self):
        
        print("######## START REQUESTS ########")

        connection = get_connection()
        cursor = connection.cursor()
        """site_config.load_site_config()

        print(site_config.SITE_ID)
        print(site_config.SITE_CODE)
        print(site_config.CATEGORY_TABLE)
        print(site_config.PRODUCT_TABLE)
        print(site_config.ARCHIVE_TABLE)
        site_id = site_config.SITE_ID
        site_code = site_config.SITE_CODE
        category_table = site_config.CATEGORY_TABLE
        archive_table = site_config.ARCHIVE_TABLE"""
        site_id = 963
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        product_table = site["product_table"]
        archive_table = site["archive_table"]
        # archive_table = f"{site_code}_Products_Archive"
        print(category_table)
        print(archive_table)
        # exit()
        max_vsel = f"SELECT TOP 1 RecordDate, Version FROM {archive_table} WITH (NOLOCK) ORDER BY RecordDate DESC"

        try:
            cursor.execute(max_vsel)
            max_vrow = cursor.fetchone()
            currentversion = (max_vrow.Version + 1) if max_vrow else 1
            print(f"Current Version: {currentversion}")

        except (pyodbc.ProgrammingError, Exception) as e:
            # Check if the error is due to a missing table
            if "Invalid object name" in str(e):
                # print("Table does not exist. Defaulting version to 1.")
                currentversion = 1
            else:
                print(f"An unexpected database error occurred: {e}")
                raise e

        # category_table = f"{site_code}_Categories"

        usdequal = get_conversion_rate(site_code)
        # print(usdequal)
        # exit()
        sql = f"SELECT top 1  SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion FROM {category_table} WITH (NOLOCK) WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"

        cursor.execute(sql)
        rows = cursor.fetchall()
        print("TOTAL CATEGORY URLS:", len(rows))
        # exit()

        for row in rows:

            cat_id = row[0]
            category_name = row[1]
            category_url = row[2]
            category_version = row[3]
            print("REQUESTING cat_id:", cat_id)
            print("REQUESTING CATEGORY:", category_name)
            print("URL:", category_url)
            print('----------------------------------------------------------------')
            if not category_url:
                print(f"SKIPPING CATEGORY: {category_name} - URL is empty", flush=True)
                continue
            if category_version is not None and category_version >= currentversion:

                print(
                    f"ALREADY CATEGORY DOWNLOADED: "
                    f"{category_name} | "
                    f"DB VERSION: {category_version} | "
                    f"CURRENT VERSION: {currentversion}"
                )
                continue

            yield scrapy.Request(
                url=category_url,
                # headers=self.headers,
                callback=self.parse,
                meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    
                },
                dont_filter=True,
            )
        # exit()

        cursor.close()
        connection.close()

    def parse(self, response):
        print(response)
        print(response.text)
        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.meta)
        # print("STATUS:", response.text)
        print("======================================")

        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")

        product_count=''
        reps_data=response.xpath('.//div[@class="flex w-full flex-col pl-xs md:pl-lg"]//a')
        # print(reps_data)
        for prd_url_data in reps_data:
            # print(prd_url_data.extract())
            product_url=self.domain+prd_url_data.xpath('.//@href').get()
            print(product_url)

            yield scrapy.Request(url=product_url, headers=self.headers, callback=self.product_parse, 
                meta={
                    "cat_id": cat_id,
                    "category_name": category_name,
                    "category_url": category_url,
                    "currentversion": currentversion,
                    "site_id": site_id,
                    "site_code": site_code,
                    "usdequal": usdequal,
                    "category_table": category_table,
                    "product_count": product_count
                    
                    
                },
                dont_filter=True,
            )

        next_page=response.xpath('.//div[@class="hidden"]/a[@rel="next"]/@href').get()
        if next_page is not None:
            next_page_url=self.domain+str(next_page)
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse)
        else:
            print('No more pages to scrape')
            cat_id = response.meta["cat_id"]
            category_url = response.meta["category_url"]
            category_table = response.meta["category_table"]

            # --------------------------------------------------
            # FINAL PRODUCT COUNT
            # --------------------------------------------------

            print("FINAL PRODUCT COUNT:", product_count, flush=True)

            # --------------------------------------------------
            # DATABASE CONNECTION
            # --------------------------------------------------

            connection = get_connection()
            cursor = connection.cursor()

            # --------------------------------------------------
            # UPDATE CATEGORY
            # --------------------------------------------------

            sql = f"""
                UPDATE {category_table}
                SET
                    CurrentVersion = ?,
                    ActualProductCount = ?
                WHERE SubCategoryURL = ?
            """

            values = (
                currentversion,
                product_count,
                category_url,
            )

            print("SQL QUERY:", sql, flush=True)
            print("VALUES:", values, flush=True)

            # --------------------------------------------------
            # EXECUTE UPDATE
            # --------------------------------------------------

            cursor.execute(sql, values)
            connection.commit()

            # --------------------------------------------------
            # CLOSE DATABASE
            # --------------------------------------------------

            cursor.close()
            connection.close()
            

    
    def product_parse(self, response):
        print('product_url', response.url)

        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
        # print("STATUS:", response.text)
        print("======================================")

        cat_id = response.meta["cat_id"]
        category_name = response.meta["category_name"]
        category_url = response.meta["category_url"]
        currentversion = response.meta["currentversion"]
        site_id = response.meta["site_id"]
        site_code = response.meta["site_code"]
        usdequal = response.meta["usdequal"]
        category_table = response.meta["category_table"]
        print("########################################page")

        raw_stream_data = response.xpath('.//script[contains(text(), "dangerouslySetInnerHTML")][3]/text()').get()#.replace('\\','')
        if isinstance(raw_stream_data, bytes):
            clean_string = raw_stream_data.decode('utf-8')
        else:
            clean_string = raw_stream_data
        js_array_string = clean_string.replace('self.__next_f.push(', '').rstrip(')')
        outer_array = chompjs.parse_js_object(js_array_string)
        raw_payload_block = outer_array[1]
        inner_js_content = raw_payload_block.split(':', 1)[1]
        final_data = chompjs.parse_js_object(inner_js_content)
        # print(final_data)
        print('------------------------------------------------------------------------------')
        target_list = final_data[1][3]['children'][3]['children']
        prd_data = target_list[2][3]['additionalAttributes']
        # print(additional_attributes)
        pdpResponse=target_list[2][3]['pdpResponse']
        # print('-----------------aaaaaaaaaaaaaaa----------------------')
        # print(pdpResponse)
        # prd_data=component_props['additionalAttributes']
        # print(prd_data)
        product_id=prd_data['productId']
        print(product_id)
        title=prd_data['productTitle']
        print(title)
        img_url=prd_data['image']
        print(img_url)
        price=prd_data['price']
        print(price)
        stock_data=prd_data['availableQuantity']
        print(stock_data)
        if stock_data == 0:
            stock='in stock'
        else:
            stock='out of stock'
        unitprice=prd_data['analytics']['unitPrice']
        # brand=prd_data['productType']
        # print(unitprice)
        # print(brand)

        multiple_urls = ""
        description = ""
        ingredients = ""
        size = ""
        brand = ""

        for component in pdpResponse:
            uid = component.get("uid")
            dto = component.get("componentDTO", {})
            
            if uid == "BrandStockDetails":
                brand_details = dto.get("brandStockDetails", {})
                brand = brand_details.get("brandName", "")

            # 1. Fetch multiple_urls and join them into a single string with | separator
            elif uid == "ProductImageGallery":
                media_list = dto.get("media", [])
                url_list = [item["url"] for item in media_list if "url" in item]
                multiple_urls = "|".join(url_list)
                
            # 2. Fetch description
            elif uid == "Highlights":
                description = dto.get("componentDescription", "")
                
            # 3. Fetch ingredients
            elif uid == "Accordion":
                accordion_data = dto.get("accordion", {})
                ingredient_node = accordion_data.get("ingredient", {})
                ingredients = ingredient_node.get("ingredientText", "")
                
            # 4. Fetch product size
            elif uid == "QuickGlanceSummary":
                prod_info = dto.get("productInformation", {})
                size = prod_info.get("Pack Size", "")

            

        # Display all extracted items inline
        print("URLs:", multiple_urls)
        
        print("Ingredients:", ingredients)
        print("Size:", size)

        if description == "":
            description=prd_data['seoAttributes']['metaDescription']
        
        print("Description:", description)
        product_url=response.url
        print('brand', brand)

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item['brand']= brand
        item['rating']= ''
        item['product_rating'] = ''
        item['product_total_ratings'] = ''
        item['description']= description
        item['ingredients']=ingredients
        item['multiimage_url']=multiple_urls
        item['qty']= size
        item["cat_id"] = response.meta["cat_id"]
        item["category_name"] = response.meta["category_name"]
        item["category_url"] = response.meta["category_url"]
        item["currentversion"] = response.meta["currentversion"]
        item["site_id"] = response.meta["site_id"]
        item["site_code"] = response.meta["site_code"]
        item["usdequal"] = response.meta["usdequal"]
        item["category_table"] = response.meta["category_table"]
        item['unitprice']= unitprice
        

        yield item 
