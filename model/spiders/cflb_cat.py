import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem

class CflbCatSpider(scrapy.Spider):
    name = "cflb_cat"
    allowed_domains = ["www.carrefourlebanon.com"]
    start_urls = ["https://www.carrefourlebanon.com/api/v1/menu?lang=en&latitude=33.8892527&longitude=35.4867727"]

    domain="https://www.carrefourlebanon.com/maflbn/en"
    site_code = "CFLB"
    category_table = "CFLB_Categories"

    headers={'accept':'application/json',
        'accept-language':'en-US,en;q=0.9',
        'access-control-allow-credentials':'true',
        'appflavour':'carrefour',
        'appid':'Reactweb',
        'channel':'c4online',
        'content-type':'application/json; charset=utf-8',
        'cookie':'cart_api=v2; maf-session-id=13EFF28C-3DAB-4E02-B52C-E5DC66BB30FD; selectedTabData={"selectedTabId":"127","productType":"ANY","serviceTypes":"ANY","pagePath":"homepageLBN2025","pageType":"Homepage","pageId":"4346","pageUid":"Scheduled"}; posInfo=food=570_Zone01,nonfood=570_Zone01; tabInfo=ANY#ANY; maflbn-preferred-delivery-area=Hazmieh - Baabda; device-id=96b1c72c85817d143216a2807dc202fd; _gcl_au=1.1.2061812544.1796384839; _ga=GA1.1.624491590.1796384840; _fbp=fb.1.1796384840159.408265571980823519.AQYCAQMD; nt_page_init_referrer=NeotagEncrypt%3AU2FsdGVkX19j23IwoPHqpyepfKs7gR39Cy%2B3ApR6X2A%3D; nt_page_init_referring_domain=NeotagEncrypt%3AU2FsdGVkX1%2B9PzJjavUzVOTuxeaErWx8LbprwnAK1js%3D; __spdt=8975941e34a1418eb48f7a19adc8bfcf; _tt_enable_cookie=1; _ttp=01M90E2STK5TT5HKS9P6D4P5HW_.tt.1.1796384843603; _scid=o4Hda1C51RsOCppJ3QxdKr-WmfWt2JiR; _sctr=1%7C1796322600000; RT="z=1&dm=www.carrefourlebanon.com&si=6316ae50-9881-47b8-84ae-59c7dd80a9d4&ss=mxhikxed&sl=0&tt=0"; ak_bmsc=8F85AE8DBCE707261B39DCFE5DC6F99D~000000000000000000000000000000~YAAQTJUjF0QJfNmhAQAAtrLbXwLyrK+wCalrN5Awn3EtWvv0WES4XqOtyh/uwfjdEuYEi/WAOABtJuO6O/LmbkkkLgdUeeZeenZEfdRY9gMcujoLxlEeb+u2tkbjqOxtdDWLh8fuL8PbdgFp2SQZlP9968mSyzpXjoUirwxNm0Wa++D0yuAvbCpKfGl/9IOsVlhvZ4bsuEe92p/AJIVaJiq75OHfQzms/LWcDGOUcChI6P/oqBTZbXFiIts0mFAr/Li3PJbItWr4YbrnWDAJ1sbXz3Apx7w7ATERao50IYsVM89xjREcYr9VhcRwj94/HyYc4bE0HweOlCmBszpTQ3WFeNUfiG3NRUOW5tfyF2I2n57n7/aCRgRfrBiyAWDokS1Bjyg5XyUZd4WEWAdT1zB0GUL5oHiMoc0uesJd+5d8tI1e+Rel74ttiw/74HShwJv15+338PluZeU2MyUG4zN6hdMi5ZhIPtw=; gtoken=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6IjI1NmI4NjFjNDc1MzljZWZiNjg5NTY0YTdjYTc2NmVkIn0.eyJpc3MiOiJodHRwczovL2F1dGgtbWFuYWdlci5tYWZyc2VydmljZXMuY29tIiwic3ViIjoiZ3Vlc3R8YjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJhdWQiOiJ1cm46bWFmOnJlc291cmNlOnBsYXRmb3JtIiwidWlkIjoiYjIyNzA2ZjUwMGU3ZDY2ZGZhNzNiNGE4OGU2YjExYWMiLCJqdGkiOiIxNGRjNTA1Yy0yZTBkLTQ3NTktOGRmNC05NDRlNmQ0NzcxOGMiLCJpYXQiOjE3OTY5MDQ1NjQsImV4cCI6MTc5NjkwODE2NH0.ZGfmuAeXcYBF_OsIb5xLo5AvQ2Hhby-Uy3jqrfPVOiPYEp5W2XCmduPxLfLb3GnWrggkGr8KY1NGz5q4L8JyMmNhmYMs--x1Ug2hYLPwYuRPEhdaHPKMUUisjvulVMGSj2cD4j-xxnDibDowETS6M0eVrl_OBXcCuM-CXBTv7dKbFEBimrAtp_jhU8fbhyqyp_LHmfTDWQfZ9TGu1H6Alcwch21BkZBPOw0QiI-cUkhBOIdazQPRl_5DikV41DhIhX6r2C8Zh82f94CnbbX-Eau6vg_TDvB5SJKvyEvd0iBb-4uAl_rqJJ5d9YkXCtwiCqDZBD7pQgkKkbH3zPWR2Q; guid=b22706f500e7d66dfa73b4a88e6b11ac; JSESSIONID=EEF8922367FB1A71182C4FD5781E6258; neo_sc=NeotagEncrypt%3AU2FsdGVkX1%2BUn0qaQpcOAryPYxsmmR0mTJbwHW8QuUc%3D; nt_user_id=NeotagEncrypt%3AU2FsdGVkX181UTY9QLUHTATXZK7rrzWsDLdTrYLUrhI%3D; nt_trait=NeotagEncrypt%3AU2FsdGVkX19D%2BNoBj%2B99pwZ9XIG9SG8JadaaM06DPnA%3D; nt_group_id=NeotagEncrypt%3AU2FsdGVkX19qSUnZOeP4BQk1MusboXGIuvGzmQXLPXk%3D; nt_group_trait=NeotagEncrypt%3AU2FsdGVkX1%2B5Ws6bW66pw%2F3mN%2F%2BLyoquWrCWIO73Bpw%3D; nt_anonymous_id=NeotagEncrypt%3AU2FsdGVkX1%2BwgwOvPP6T%2FaT9e3D1gsHW75EXnD7qUYEMgycRv3J6%2F8SgCG2JvyBRtg%2B56I2Bjt2VO2n%2FIOgNcA%3D%3D; neo_session=NeotagEncrypt%3AU2FsdGVkX1%2FO%2BFXLq39F%2FOJBPbKu6hzPnegJtN05LJNKOi5wokTiEmW5BVnbizuCwANsjM6tqcQx3Wpvx1KJuRfYcTBha3aGSkUBUGEm2Cyhg58Uc865Ium89loNC%2B8n3tIz7tFfaOinQyXI8eQMyA%3D%3D; cto_bundle=d-p-419GSWEwRUZnS01xQ2JuNTVpZjklMkIyaEoyUiUyRldlQ3FFWDQlMkJ3QnJjdTZzYWslMkJTZ2RJTFVxY2JYJTJCampqZ3h4V1R5dUElMkYyVnZRNmVleGJoWGo3eUM0WnZGazAzMk50aW1vTllCSmpZdjdIMGF3RlpRSkI4TzZQck9FNGVzSFhtd1pXTjNGZXdpUjVndGVwNGpLVXFIa3VVN2picGIzNWx5VExZak1YZXk3TnJFeHclM0Q; _clck=1ptw2i9%5E2%5Egbv%5E0%5E2529; _clsk=o8r6p6%5E1796904572974%5E1%5E1%5El.clarity.ms%2Fcollect; _scid_r=vAHda1C51RsOCppJ3QxdKr-WmfWt2JiRmPRqaQ; __privaci_cookie_consent_uuid=ae092413-239a-40f2-8a83-4fb3864a9317:2; __privaci_cookie_consent_generated=ae092413-239a-40f2-8a83-4fb3864a9317:2; __privaci_cookie_consents={"consents":{"585":1,"586":1,"587":1,"588":1},"location":"MH#IN","lang":"en","gpcInBrowserOnConsent":false,"gpcStatusInPortalOnConsent":false,"status":"record-consent-success","implicit_consent":false,"ct":3,"gcm":{"1":1,"2":1,"3":1,"4":1,"5":1,"6":1,"7":1},"ts":1796904601}; __privaci_latest_published_version={"v":6,"sync":0,"kn":"","cid":0}; ttcsid_CL6D483C77U0SITN6L80=1796904574142::fb3o272S-g_gfkI0F0u7.2.1796904827391.1; ttcsid=1796904574143::oueK4S6T08PqM9SFHzJE.2.1796904827391.0::1.-12458.0::258043.3.30.796::242574.19.636; bm_so=837B8E7B342D34040EF82DB40FC316E4E9DE15F68044A7FD8846304BEAF89F6F~YAAQVJUjFxROnuihAQAAm/3hXwoGSGXVTnLYs+ssaV6O1+wfutJ1Q8wqeGDJE/G5Kp2HS7CuIpWJjQaj4dL8b+WsT/ZiNjhfD05JP1s/gHlI3OTxHFbvlosQzJf6nKeL962kNAuzsz4xU7rDjf2Kdw5FnEACNeuCFT4CG57SPMJOInzA1psj1ms0gwbJ/Rfx7tak7k7lv8fjJv8UMuRn/PL1T2SljRWb2DHMFSqSQSOmYoqLK0a4iNXJ++Kq8KJhJv9U2o2nBznm8xRjZnk+tJQ8rv6DYQ6znbjFG3maf3mJrk/4vsg5e53NofRisb4xRVwosOTZDoxyOxvqunR+Il872rhXcStYFeWMMKgiZfIgdbTKm4uDKIs3vSxsfgPsH50PEIVxcBJXhhOrc+zMt9exVn6NhCXlFyEmcI2f0K0qYboU56aAu+Zlj3rL6b3Svmj3mIyrGaacZCNphBDTxUci0BgYdY/JvfyNslu4ZImJ7pNUMrM=~4; bm_lso=837B8E7B342D34040EF82DB40FC316E4E9DE15F68044A7FD8846304BEAF89F6F~YAAQVJUjFxROnuihAQAAm/3hXwoGSGXVTnLYs+ssaV6O1+wfutJ1Q8wqeGDJE/G5Kp2HS7CuIpWJjQaj4dL8b+WsT/ZiNjhfD05JP1s/gHlI3OTxHFbvlosQzJf6nKeL962kNAuzsz4xU7rDjf2Kdw5FnEACNeuCFT4CG57SPMJOInzA1psj1ms0gwbJ/Rfx7tak7k7lv8fjJv8UMuRn/PL1T2SljRWb2DHMFSqSQSOmYoqLK0a4iNXJ++Kq8KJhJv9U2o2nBznm8xRjZnk+tJQ8rv6DYQ6znbjFG3maf3mJrk/4vsg5e53NofRisb4xRVwosOTZDoxyOxvqunR+Il872rhXcStYFeWMMKgiZfIgdbTKm4uDKIs3vSxsfgPsH50PEIVxcBJXhhOrc+zMt9exVn6NhCXlFyEmcI2f0K0qYboU56aAu+Zlj3rL6b3Svmj3mIyrGaacZCNphBDTxUci0BgYdY/JvfyNslu4ZImJ7pNUMrM=~4~1796904975880; storeInfo=maflbn|en|LBP; _ga_BWW6C6N1ZH=GS2.1.s1796904570$o3$g1$t1796904984$j52$l0$h1574689226; _uetsid=8e07df60f49211f1b2ef4dfd80296a91; _uetvid=76aff880efd811f1b79e49be179e702a; bm_s=YAAQVJUjF8NVnuihAQAAeiPiXwYS2AWOI137yelv0Eq5fnRctnARgeigKWvEfRq0YZiA+1qJNqoQ1umFeMZMec0kgZDkCQgudbhB+vjIfZV6Waa6idZPVws+5E+zmeevF5WEuSoYDpMoEhknorYPW+ROorjTWw8ZZO1oGsB/hvSYTx1ugjkJHLZKz27Nznt40q21g7fJVaKSkuqV1Sm6k9WpDZ9d5CZUyHICSL+wkcSqSA50lMWRa1niuVb6O2dWlj/CUeeY5MewGnkU7jDZko8QQxW6JjsFzSgBjMkr9hZiXRkNUtr0i3UxMkRF//ZzbnzzCUWzSMSPLUy87DBBz5hS+WYE8+fUDpfAXCrAljDc6DnXwhqWY1FgcYMWBiWxyWd2OZU1zy9c8szNdlweDpgGWZyMHxdhsIDeigym0f4LcMplUDQotCbi6Q/2tiZO256Zn9YRQNSXl4bvEnJ9Rz6HUIVSVcfG6tOYbp3tLw9kuqJKWoryIhffaYjU+spVajKsvC+UEKja0pSooJ7+rzW6GnIquiIc2BmzJwkYz6l7JD0TiA68Aw2/G0Y8J5OKx6HsJFQaBCIFRYivYQRxzqyVrxVPqVaFMIEjBi+aHUHumz9btI5ccZRD0XL08IXJxG70o3PjbyJmjf67yma/Wf/5cDpoqN25oAsy8CM5vb7A8Edjs9rUVt4XAEtHhTNVbiBWTm19EhM/yoBANEF4T6+fJU26Pxr9snXfJGK5bgFP2ussccTMaUI4UxlmNoh58tRfRD+lbQ2y/hOv972O29jUaxKLs/at5KbPP9cn+PzzsG+OZnctcYqfraqQoVpW1qdne/TaAvuYvIg2PwQ2kFpitrYvaRFRNUnsCjmYGEplLuHve+XDYvxEMO7pkbo3JWTQ8nOht3bZ98s/WSnyUyVLxfajt+eQ9QvdPVHAZYsm8rba1ba6dOIAt0kGRT+4vyYUGWPQlGi9A/CKSR/FYH9pbywhzKfVDIrUMgFcIqasYgC1zsiped/gl58p2Fvl3fQ/JL3z4Og20HGJEvDzUnNtpqwcsYyorDrYBnPDBWD/5sk1FqRM3ze4NphBUv7FotKXiWGXufNVAabkD2E=; bm_sv=B3A329A58DA4D805DB0FF49CFAB06892~YAAQVJUjF8RVnuihAQAAeiPiXwKWyf9UAq0uyD87B0efolsjlsb1lsC4GceVQSlXH4z4N4+uJErzDicEl6WZF9imF28zK86c485z5NXF0s/N2cxtDjUVYbAeLyHR4TrN7oj/RosWXSiKkLh/eFAEhVt1ooBbXDq371scj/vEPnKuaXvZSORbB7s3xul4vOg5b5AT8OfS55hmnRBwUoGvu8PjCeGdjy9tX9GwcuBSAnCuAfJTDfQZ9K9WV/hvphNn/9YWRE/U5nM1NA==~1; bm_sz=1978C25EF1FE0519C1BB3C061840798B~YAAQVJUjF8VVnuihAQAAeiPiXwJ/ic7BT7iap1mzZ463/Of8JPddncBeS/tjZ3WzN4U1qM0A+Vy/C7FngSm6rfK8RxSVPfAmWeH5qdOmWSPZ2ikWo8SYIKB7fglwUEjarJ9Zu4j+CwyZ/fg885xBxu2sQPqDI93hhQ6NFihyANutyD1pInTzaPIIgYI+s9sigU1D6drplSRwBMYJP/faEYlvM+O8Z6q6UdL4ppEAhJFOyc8TnEiwwLsxkTh5AF1NI0He6Zk+ffWzjO2ziFI1krd7HWK90SQQljNIogjDe8FpjYJdYEjAUZIKSECzdzjTOf91+gaPgKHS+c7a8VkpIfNO1S+F/GckmJDdVGoiTC9FJVvVfyXUEjs+PHiSg9k/AA3uG/TUgUxUk2IoJq77LzhL5dFm3ton0oWv4g3KMgRjhZeTUehraoz9~3359795~3487555; _abck=E8A2F297635220E80BBB90754EA00C5B~0~YAAQVJUjF+hVnuihAQAAKSTiXxGPucrWJ9VHJREdp8Uqd4z0JYuUL1GYvfP1TrIA5DgKrXdhmfc4DGE5go7WMxpBGgRK9YkJ9IWabwsg5PxW217VMGTtTBWUI+v2HW7islt3I8Iv8HgcVpVbl3bfijeFrbxCJSOXKUBNgcIkIuradOq2vcL7e6lj0GDEJfuSIBfpklz9ekNuU3YkP3NIBchN8T5Kip8apXTVDQYu53yBQ7ZbBMsyhlT0byw1/7pcQ8CRU0sZ5yfp5K7Xg6Z7WGPWS3X4C4rAtsORxapGPRFHKYx/2qjAvgk0yAs1jjelwNpT+KQi9meP0MEKImZKpsdXFVSmK6t/Mp63iIKKb29oVnSRZoY+Uf77fMOJprnVVHLRB3Q4i9Xv8/y35Faj+AP7k+noR3n0FtS32ZfKLzJ7bhpg/2+CP8nadpc2ehzPWAzpth8rKnuTQXCCduR3gOUjqnTmxeIaicW1PYpQAch6y7gDRmmqpJIXQHHJl7rNjh9bDpIFrBxP+NqC1c5n3YqqpQ/cf6YCIYE5OJugGMmqmhnPZEkSJ39eVUgYsZeB+IMvGhVAtNXg8bWqrSwC6WQVUbjtqFwfLhC1+DYmv1DtCw3TctINfD2txiylbEqAhHUfem/1hUPNDkLwVbu/g/Rt2MFK5kHgO9oPNL1TjswTZAqrglXouEiXzomNN/LLVAycllD3Mhux2aLU9lnq7EMvreiWg0EwssCVd4Y9gZnXVDCSAje/N7ngAIxehh+7R6pdP+jcYnuPbVIbYXPTL01R403h7ok9YlGa7eIyIepWvQQdaPFkLYyuxFNoA5Afy6bkA9O/oj6hsgZPFkg6jJYJgysomVC0b0yYvjzu17RMeRYsA5SdY2G4nhg9gQEAJQoHItz4UqeqHGF/JYhnJl6iuzfjuA5ttfyYouWASIFkavyXH9f2JD0i9vCCcGK0u5IPJlyG+tw4qD3EWeL++Eqopv2S3hUpFiRuKKOoSKNgTAf/b7VPW+fOatJ2fGZSSkG7Mk/CqH25NED7U/RshgmzV59fhFSD~-1~-1~-1~AAQAAAAG%2f%2f%2f%2f%2f5eyWhyU9Dp03ixwpDsjpPKFEsl1UGf+bBqiL1EY3FlkehsXhlC4FUtGiY8ZIgv9l1bM1USG5Nog2GQO7ZnyubOChgRPzYUTRLyWqw8ulfqgdasEC7PQexCNKBafAd05jWcMY%2f4%3d~-1',
        'currency':'LBP',
        'env':'prod',
        'hashedemail':'anonymous',
        'lang':'en',
        'langcode':'en',
        'latitude':'33.8892527',
        'longitude':'35.4867727',
        'mw_sellerflex_enabled':'false',
        'newrelic':'eyJ2IjpbMCwxXSwiZCI6eyJ0eSI6IkJyb3dzZXIiLCJhYyI6IjMzNTU3MjAiLCJhcCI6IjExMzQ1NDE1MTEiLCJpZCI6ImZjOGNkOGExMTI3NDMyNDYiLCJ0ciI6IjczYTkwZjQ3ZjVlN2YwODgwMjA0NWRkY2I4NGQ4YjVhIiwidGkiOjE3OTY5MDQ5ODc0NzR9fQ==',
        'posinfo':'food=570_Zone01,nonfood=570_Zone01',
        'priority':'u=1, i',
        'producttype':'ANY',
        'referer':'https://www.carrefourlebanon.com/maflbn/en',
        'sec-ch-ua':'"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"',
        'sec-fetch-dest':'empty',
        'sec-fetch-mode':'cors',
        'sec-fetch-site':'same-origin',
        'servicetypes':'ANY',
        'storeid':'maflbn',
        'traceparent':'00-73a90f47f5e7f08802045ddcb84d8b5a-fc8cd8a112743246-01',
        'tracestate':'3355720@nr=0-1-3355720-1134541511-fc8cd8a112743246----1796904987474',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',
        'userid':'anonymous',
        'x-maf-account':'carrefour',
        'x-maf-env':'prod',
        'x-maf-revamp':'true',
        'x-maf-tenant':'mafretail',
        'x-requested-with':'XMLHttpRequest'}

    async def start(self):
       
        url="https://www.carrefourlebanon.com/api/v1/menu?lang=en&latitude=33.8892527&longitude=35.4867727"
        yield scrapy.Request(url, headers = self.headers,  callback=self.parse)

    def parse(self, response):
        print(response.url)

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
                    "sub_subcategories": sub_subcategories_list,
                })

            # Send the complete nested structural branch directly to your pipeline
            print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
            yield category_item