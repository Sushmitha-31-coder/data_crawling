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


class CflbProductsSpider(scrapy.Spider):
    name = "cflb_products"
    allowed_domains = ["www.carrefourlebanon.com"]
    start_urls = ["https://www.carrefourlebanon.com/maflbn/en/c/NFLEB2020100"]

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,
    }

    headers = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language': 'en-US,en;q=0.9',
    'priority': 'u=0, i',
    'sec-ch-ua': '"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'document',
    'sec-fetch-mode': 'navigate',
    'sec-fetch-site': 'none',
    'sec-fetch-user': '?1',
    'upgrade-insecure-requests': '1',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',
    'cookie': 'cart_api=v2; maf-session-id=13EFF28C-3DAB-4E02-B52C-E5DC66BB30FD; selectedTabData={"selectedTabId":"127","productType":"ANY","serviceTypes":"ANY","pagePath":"homepageLBN2025","pageType":"Homepage","pageId":"4346","pageUid":"Scheduled"}; posInfo=food=570_Zone01,nonfood=570_Zone01; tabInfo=ANY#ANY; maflbn-preferred-delivery-area=Hazmieh - Baabda; device-id=96b1c72c85817d143216a2807dc202fd; _gcl_au=1.1.2061812544.1796384839; _ga=GA1.1.624491590.1796384840; _fbp=fb.1.1796384840159.408265571980823519.AQYCAQMD; nt_page_init_referrer=NeotagEncrypt%3AU2FsdGVkX19j23IwoPHqpyepfKs7gR39Cy%2B3ApR6X2A%3D; nt_page_init_referring_domain=NeotagEncrypt%3AU2FsdGVkX1%2B9PzJjavUzVOTuxeaErWx8LbprwnAK1js%3D; __spdt=8975941e34a1418eb48f7a19adc8bfcf; _tt_enable_cookie=1; _ttp=01M90E2STK5TT5HKS9P6D4P5HW_.tt.1.1796384843603; _scid=o4Hda1C51RsOCppJ3QxdKr-WmfWt2JiR; __privaci_cookie_consent_uuid=ae092413-239a-40f2-8a83-4fb3864a9317:2; __privaci_cookie_consent_generated=ae092413-239a-40f2-8a83-4fb3864a9317:2; __privaci_cookie_consents={"consents":{"585":1,"586":1,"587":1,"588":1},"location":"MH#IN","lang":"en","gpcInBrowserOnConsent":false,"gpcStatusInPortalOnConsent":false,"status":"record-consent-success","implicit_consent":false,"ct":3,"gcm":{"1":1,"2":1,"3":1,"4":1,"5":1,"6":1,"7":1},"ts":1796904601}; __privaci_latest_published_version={"v":6,"sync":0,"kn":"","cid":0}; future-express-delivery=false; bm_so=7F6E342CD5FF03A5B204742C0166C0CCE2817F6EE317992BF96A1A5573F06E3B~YAAQTJUjF2FYQ9qhAQAA/gVpcwrnaLphx/eLEDfFSf0ZrblVbFum8gru18w//ax+KnN4N9pPvWZNoGcZnsa4CbakLuLO9u/WsHl5FSrBqHKPs0JikF9G0PkZj/0/vdfFc7Gu6Xrf20k0Ixhrn6tM5TvdtfQPHecBLk07tIl1MlJa0hwXt1iZ9aEcTzgTLxG7NC9yzXZUSdUDMhUsgvVsF/hTmwFI/GwrLk7lUp51aIVDWG/IdlT51EaZhLTZA4FK0RvKtw8IPKqYOibNrSZjHAhXj3t/d4SUFAlCzehoTWU6GZU8fIEZlavg6c2bdfOXKySteDJ5Nr6FkKVN6ENdlxPylPLhIYS4AL/cLW6cSybf29wBD7uj7qFVDxrLXOYH6oF/Y/JALU+rg80eCTLuzzRcdqVJWaWEiYUZdYPg+mk54FOaa9mmHC1KtUjrTsxT9ACZrlJa8jeCyPWLXJVuJuVx/cuZuxGAGzX5sRdF05XSzfdDNj4=~7; ak_bmsc=1F5B892211BDC096B11B19C3142A9FB1~000000000000000000000000000000~YAAQTJUjF/JYQ9qhAQAASgppcwJcuH0X+aeGyWeesJaQNPE2K3HB2KGvakwtDeilW+EYjlAuAwCjN26RGZMOwKxrXB/XcITfQ/iw0vjKLb8vj4wrviEeE2P3PTUFBGTwPkPxVWmieWvWORFecMtO441TFLLvYj9NVWEJEove20SvnASiKlCOBvvReEyH6D9LA2vP/CoMKvE47MeRx3SbCB6wwJlJzcN5F3mKhmgln05z+1OYJsNub1A4q43uxIq+UgWjBV5Sr2OdIS3bcy0ozDivTffwUjPy/hXJwhzDSHa+7g+pG0WQF7FRA7FXzlWokLWv0yFbN6C0YX0ZRHo0fp8D4C30RsB9RJmBLBM2eKBrefRNvgGFuMcn51HCHP6Ygj+s4TGZnsqLmiMbQHyBwxWOnfgO0xV4WFK2JSWmv4xTGgrJLaO0wUL8noQab9bjvN12pAsgscs7lRzB43tJwtHgXhF1xt4eEdU=; bm_lso=7F6E342CD5FF03A5B204742C0166C0CCE2817F6EE317992BF96A1A5573F06E3B~YAAQTJUjF2FYQ9qhAQAA/gVpcwrnaLphx/eLEDfFSf0ZrblVbFum8gru18w//ax+KnN4N9pPvWZNoGcZnsa4CbakLuLO9u/WsHl5FSrBqHKPs0JikF9G0PkZj/0/vdfFc7Gu6Xrf20k0Ixhrn6tM5TvdtfQPHecBLk07tIl1MlJa0hwXt1iZ9aEcTzgTLxG7NC9yzXZUSdUDMhUsgvVsF/hTmwFI/GwrLk7lUp51aIVDWG/IdlT51EaZhLTZA4FK0RvKtw8IPKqYOibNrSZjHAhXj3t/d4SUFAlCzehoTWU6GZU8fIEZlavg6c2bdfOXKySteDJ5Nr6FkKVN6ENdlxPylPLhIYS4AL/cLW6cSybf29wBD7uj7qFVDxrLXOYH6oF/Y/JALU+rg80eCTLuzzRcdqVJWaWEiYUZdYPg+mk54FOaa9mmHC1KtUjrTsxT9ACZrlJa8jeCyPWLXJVuJuVx/cuZuxGAGzX5sRdF05XSzfdDNj4=~7~1797232594298; gtoken=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IjI1NmI4NjFjNDc1MzljZWZiNjg5NTY0YTdjYTc2NmVkIn0.eyJpc3MiOiJodHRwczovL2F1dGgtbWFuYWdlci5tYWZyc2VydmljZXMuY29tIiwic3ViIjoiZ3Vlc3R8YjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJhdWQiOiJ1cm46bWFmOnJlc291cmNlOnBsYXRmb3JtIiwidWlkIjoiYjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJqdGkiOiJkZjBmNzBlMC02OGEzLTRjOGUtYTNjYi05OGYwZDg0NzhjZmMiLCJpYXQiOjE3OTcyMzI1OTQsImV4cCI6MTc5NzIzNjE5NH0.HB96G7MUwjxr15zYbwEmd31ft4fDV_ndsSDfoD6BfWp2-So5YnL36ryfijAt14JV6oN9FYZWmsjRN9YN64EgbE-moaVLEGctbWyF-u0f09Dp9zacPr1IHiOlyIOpMnrH8JzJJCWOl1CxDk2F2CH0UxEPU9yBu1n-rnnXcwN97ryg_zkdTAptufuri01bMaHjhPud1_xh0jAn95OuQG5sp8Eo26O7NJV7cKyE2pBp5Fa990HM1ITEVZEvwy7Y-AczuYgqyEWh_3lj0Q2M1OypwysE6flTTlaAMWDdqzK2WJDiMFVLSBR2ixaJnKWoDAhvPadUzlGjJOABTvRygdHZVw; guid=b22706f500e7d66dfa73b4a88e6b11ac; JSESSIONID=7F1D3A06E64948EE2A3FFE791E29B870; _uetsid=4df40200f78e11f19df727f1748fb81f; _uetvid=76aff880efd811f1b79e49be179e702a; _clck=1ptw2i9%5E2%5Egbz%5E0%5E2529; neo_sc=NeotagEncrypt%3AU2FsdGVkX1%2Bx8YaoOBrKzmR7cK33TdUyff%2FN2v3s79I%3D; nt_user_id=NeotagEncrypt%3AU2FsdGVkX1%2B8JvXaZpw4UzhwZohCsg%2BJeGaJ2pWWhvg%3D; nt_trait=NeotagEncrypt%3AU2FsdGVkX1%2BxQSI2VN%2B%2BS6Jocg6dL8tp0CVL0AsQCKE%3D; nt_group_id=NeotagEncrypt%3AU2FsdGVkX19ajdZeX8QzNEijfAQZkhrmfSnMeuzI9Fw%3D; nt_group_trait=NeotagEncrypt%3AU2FsdGVkX1%2B2AyNETmG4DoUfViF%2BFcM13RGlUj%2FM764%3D; nt_anonymous_id=NeotagEncrypt%3AU2FsdGVkX1%2B6NEMJQV6iXZx9Jc11dxgmBWn3Whxo1%2FJi4Z8hpHLEzRqlMxZqZmqA7cOvcrwQ%2FS%2FY7X9z7PYZqA%3D%3D; neo_session=NeotagEncrypt%3AU2FsdGVkX19HCF74lFHYWe0EaLGMBa0F7SLv69wi6FPhJWCoBV2CSmCI60v2xPMVrg0lbcpFb49vsLdSHcihcL%2BAQhHOtQnB258NbCiq%2FAvKO6E0Aewln0KjbbUSwcSZl3gxIvUAP3eR9S%2FOiHCdLw%3D%3D; _scid_r=sAHda1C51RsOCppJ3QxdKr-WmfWt2JiRmPRqbQ; _sctr=1%7C1797186600000; cto_bundle=H_ZTvV9GSWEwRUZnS01xQ2JuNTVpZjklMkIyaERUUjBEdnBtajE3TWRtanh4T2JqTHRrcmdoRG0wR0cyWHIwbEJuSXcwcG1NcnFMSGo3SDFvRkc5JTJCbUh4WE54OSUyQjZGc1YxWmhvUE54SjlheGVQbXRqcEtaY1JnQnAwNEclMkIlMkZqSFlQc0R5ekFEMWg5Nk8xJTJCNkNyJTJGYVJodUhSOGEwS3VQR3hManFqdWtpRTNxeGpMRDNobyUzRA; storeInfo=maflbn|en|LBP; _abck=E8A2F297635220E80BBB90754EA00C5B~0~YAAQTJUjF3ltQ9qhAQAAK5ZpcxFDQLrss9ZDbx+35kIF+0JNlNtOXAQ60P470QKCluVDvT9DsXtWLK/Lh0mgo4GQwA+ou7exf7GmnGcgX58lxpQNisyCWEUGPDvNh6Nwknwn3whnDfzHuH98FBwDrsbSPxa5BAXLE0HowFL9cKGnE5e3T9dgKRakObZBHjMmt0WGqY+ZR75fMDv0wOLvShnGKjLrTQysgg4SxRPhUvjQmk/AT/qly2nzKqVcC/gK31foOIlK+i/L4vRCMEh03xrx9QTneLdJnCKD89oyBX2Mbz/kmAdKuu1POwjTslLgcGdMvnVDWV4peOOH6ufRlW9r1Bi+Yb5ahOQyV7qtotWC/oEc/2xttz/Ib+vgu2snr5nLyhPLRICuRqnlWnrpoRWl9jgCDPwP/cJWHpAMAn/Gpb4cbmLo4A/3NOhsFoxKAe5iQL0tQptXteGy4Tc17gcj7D1SsN7wXmRRikPEd13xWzbWVZ3PpvN2/vAHx/pSB13MSQEljpnY/OjLN8quezZjWXfUjQgNfh7JP9DqVvwSHKe4IYVkIyL9ArJhY+m8ABKxux2knZTD+f8ETovYJUTjgltSxE14ImBzVlIOMLTo5aISZ0O7OkK6sCk907GMzdRUhSIMRDfICLXQ/BHEZhzmpgIcTOl7JIFaR0r9dXETxfq+IJY5shjN6P2sMA/KV+51Gn4kpFEazSa/UIWmEq6FmDANK+7ujyhJIBEYXhRx0WoS3VlqHO3x9y9u3HHpeakJq8cZbZ1ch2+dWZQg4675yov1eWLSoh7RyeIiqmaY8tFYBTz1RfrmtSl4YYpwjGLnwqG7HkmLOnIj+GkD4yd8F7HPjjmcrYku48Tr05h2W7g7/i5p5vUxxNm2KSTB7WqB5I0jL1QxY8TBH0NWCsk=~-1~-1~-1~AAQAAAAG%2f%2f%2f%2f%2fzG0iaZz1jXuDlEeJ08IGAIV0Pkb7ReryWMrH8935Gj8ynjMAHqHuxcZzXHQY2Ix3cw8qHki0kNrtme%2fWUgmm89N%2f1pGgKFgv3Ll~-1; bm_s=YAAQTJUjF3ptQ9qhAQAAK5ZpcwZ1ogf8WvLit/0zla/N6qxIzHf8n0FD5HFAzOySGsgxfYtR7wYfzxX5fiZbKHw/qMHFbGwXTDNAxX1ENVPS7EvBfakHWOqY9I4ovaPYFqUOKkb2IUzfNSECu3+DySubDoYbf7lsiXv6nc9+XYRfJOYmjJqRVdhudGGKHUaf/4/+qpvXLDdpP8RDVlq4w3M5waf5ynGwjtgkzXaDYXtDETgncReUETKJ5+WhLUAAZMNqX6eGH55fBdLfpmZRm6s+i8aJCUEMq4sGWWt+raHy/+e45eIMCCnxKMoABfZX8dMJqALgOXUQ5eEYNOPBeo9Cm9koHgjgG8mBCReidfPb+IPFR7BaVw3NUdvXUQVVyZsUaTE4O1znDB0gLvrTimIaRbKWkxQ91EpvVX19ZU3Xox6sROuA7NvodRm77wgiyrKkNOBfgKWsKtHyT2sTYq3bYTRuIIdeWnGdw5WUxFcJjxRaNh9fuWMxYH/U7eNLE2//KZ5BTdqPyvLLi2qL6ZjZauWSsFr322RVzY7ScFEt8hgnfsCBCcoOt78rvHqYRplYuko/ZHJl9VCz9CqZsSCcgCE64ZCH35Bjhmy+HAJu3sQ5+Jg4RVAYm8PAX+HMONXPespDF67blEZDpkol8+tfdl9zaKISRzB6OluLPeBxp4feNwbbWqXWTIYvOVQL9CuXBRCGruQLq/Qr6G7jZo0Xkjl3W51v4N3VElG5OyEgeEMugKKAwjOtMxGzFElLWogD9zMmi2zSP3IbLiv8hFz6TyyxKwjNaHHWWyMYMduG6vPGG1yiB/pW+uW6hLNMrKEKxv0WWTzLQLDepruOvhtGfHd/VI+CSl+SERdStRQC96a9mOUgGu9bMqx713CTOyCulW4R4KBEXmv3flc8MHn9So2BYGrtba9iVYF32WbCz4yLwvHID6FMaokey+fxGpyjAFYQa+KzsU8l7ojGnYR8B6SYdsaaEi7sOz9blYNmz7wxN1mO5j377fdj0fAB9kWX49Z5nrKvWF+T9/Inagb1Y7t2eDBSj7ppwbWlV8eFcUJ++JTaU7ak9baVAwzEMwWbub9qQooevH4W7Sw=; bm_sz=46D3E1AE9463776C83A7D287FC0FAD5F~YAAQTJUjF3xtQ9qhAQAAK5ZpcwJ0jESZA69k8LEfrjy9kQ4gIqFDadS1/kRuQVYxhO/FIZeUpqS6hQFvYyfYZayzTzESqI9kWlgcNJ+mVgM5SrIXBWhh3zByYt4p96rLSJBF66p4vorZ0PUnd52EW2362lAIRcvyt/NJDhjETq/vLVnI+S32+i7MYbODi7gR5ek7DVjDhtGSG7PNaRP2wZUg/oIRXbAZ8rYkU+lCw1pMzpb6Ol09DDToxsUHvcubGRRB7709w3KEcddTAQaqZEtMKUDWA+j0HgPJvY5bZUGsmr0q0jaZsksmva5f6ZcbEO6r1OldL63vXC1Yea8U8iIXRqctaN8G6gZH/sFZtWC8nRhxxPKSR2WwtY9sMZAXehTdQ3R7rz9Yjd7oYOJrRXzhAo/DQ4tLGbJ7hNiEu1klibayHtlZQ0Aw08gvVQ==~3359280~4403508; ttcsid_CL6D483C77U0SITN6L80=1797232603899::MxV490_KBxfH38xzRCmL.3.1797232629850.1; _clsk=1s7kug8%5E1797232630365%5E5%5E0%5Ea.clarity.ms%2Fcollect; _ga_BWW6C6N1ZH=GS2.1.s1797232599$o5$g1$t1797232630$j29$l0$h301906266; bm_sv=36DC89F8D623402B345509C1CE3D0A6E~YAAQTJUjF1GcQ9qhAQAAkLhqcwLfbJd9npooOZpJYQ3OX4Vsyv4+9CVgB/XeYQpMPWA06Eg4fMq8TFAnMUMRev/uxlMdrJNSoTBVlH6YNWnKZjU2J5UxJRCikZD5Z8j06Ad54XjGoHR37c9guRBea8ZXOOri44S03mAp2x5aZNh4O2dYsO+gHIELjZCWi6sOqj0eBzid2JM2WX6Ho6vZGCD6LW5QQj/XzrGZsGolpvjq4BfvQL/0KFEkP/5Z5iPcLKkKqcnAB42K4mM=~1; ttcsid=1797232603900::oSCsIj3vI8BUUvuHkH0X.3.1797232629850.0::1.25850.0::21151.3.480.533::99684.38.2950; RT="z=1&dm=www.carrefourlebanon.com&si=6316ae50-9881-47b8-84ae-59c7dd80a9d4&ss=mxmxvqy7&sl=1&tt=1zn&rl=1&ld=27z&nu=3ngyt4lv&cl=prf&ul=2ldp"',
    }
 

    domain="https://www.carrefourlebanon.com"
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
        site_id = 1294
        print('-----------------------------------------------------')
        print(site_id)
        site = get_site_config(site_id)
        site_code = site["site_code"]
        category_table = site["category_table"]
        product_table = site["product_table"]
        archive_table = site["archive_table"]
        # archive_table = f"{site_code}_Products_Archive"
        print(category_table)
        product_table=product_table+"_Temp"
        print(product_table)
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
        sql = f"SELECT SubCategoryID,SubCategoryName,SubCategoryURL,CurrentVersion FROM {category_table} WITH (NOLOCK) WHERE SubCategoryID NOT IN (SELECT ParentCategoryID FROM {category_table} WHERE ParentCategoryID IS NOT NULL) AND PriceICCategoryID IS NOT NULL ORDER BY SubCategoryID"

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
                headers=self.headers,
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
        print(response.url)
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
        reps_data=response.xpath('.//div[contains(@class,"relative flex flex-col gap-xs group mr-xs rounded-lg")]//a')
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
            yield response.follow(url=next_page_url, headers=self.headers, callback=self.parse, meta={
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
                dont_filter=True,)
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
        print(response.url)
        # with open('cflb_data.html', 'w', encoding="utf-8") as f1:
        #     f1.write(response.text)
        print('product_url', response.url)

        print("\n======================================")
        print("CURRENT PAGE:", response.url)
        print("STATUS:", response.status)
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

        text = ""
        for script in response.xpath('//script[starts-with(text(), "self.__next_f.push(")]/text()').getall():
            data = json.loads(script[script.find("(") + 1:script.rfind(")")])
            if len(data) > 1 and isinstance(data[1], str):
                text += data[1]

        decoder = json.JSONDecoder()
        prd_data, pdpResponse = {}, []
        for match in re.finditer(r'"(additionalAttributes|pdpResponse)":(?=[\[{])', text):
            value = decoder.raw_decode(text, match.end())[0]
            if match.group(1) == "pdpResponse":
                pdpResponse = value
            elif "productId" in value:
                prd_data = value

        if not prd_data:
            self.logger.warning("Product data not found: %s", response.url)
            return

        product_id = prd_data['productId']
        print(product_id)
        title = prd_data['productTitle']
        print(title)
        img_url = prd_data['image']
        print(img_url)
        price = prd_data['price']
        print(price)
        stock_data = prd_data['availableQuantity']
        print(stock_data)
        if stock_data > 0:
            is_available = 1
        else:
            is_available = 2
        mrp_price = prd_data['analytics']['unitPrice']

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

            # 1. Fetch multiple_urls and join them with | separator
            elif uid == "ProductImageGallery":
                media_list = dto.get("media", [])
                url_list = [item["url"] for item in media_list if "url" in item]
                multiple_urls = "|".join(url_list)

            # 2. Fetch ingredients and description
            elif uid == "Accordion":
                accordion_data = dto.get("accordion", {})
                ingredient_node = accordion_data.get("ingredient", {})
                ingredients = ingredient_node.get("ingredientText", "")
                description = accordion_data.get("description", {}).get("description", "")

            # 3. Fetch product size
            elif uid == "QuickGlanceSummary":
                prod_info = dto.get("productInformation", {})
                size = prod_info.get("Pack Size", "")

        print("URLs:", multiple_urls)
        print("Ingredients:", ingredients)
        print("Size:", size)

        if description == "":
            description = prd_data['seoAttributes']['metaDescription']

        print("Description:", description)
        product_url = response.url
        print('brand', brand)

        ProductCodeName = "SKU"
        ProductCodevalue = product_id

        item = ProductItem()

        item["title"] = title
        item["price"] = price
        item["was_price"] = mrp_price
        item["link"] = product_url
        item["img"] = img_url
        item["sku"] = product_id
        item["ProductCodeName"] = ProductCodeName
        item["ProductCodevalue"] = ProductCodevalue
        item["is_available"] = is_available
        item['brand'] = brand
        item['rating'] = ''
        item['product_rating'] = ''
        item['product_total_ratings'] = ''
        item['description'] = description
        item['ingredients'] = ingredients
        item['multiimage_url'] = multiple_urls
        item['qty'] = size
        item["cat_id"] = cat_id
        item["category_name"] = category_name
        item["category_url"] = category_url
        item["currentversion"] = currentversion
        item["site_id"] = site_id
        item["site_code"] = site_code
        item["usdequal"] = usdequal
        item["category_table"] = category_table

        yield item