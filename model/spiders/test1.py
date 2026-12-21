import json
from urllib.parse import urljoin, quote
import re
import scrapy

from ..items import CategoryItem


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

# ---------------------------------------------------------------- 1) categories
class EurokosCatSpider(scrapy.Spider):
    name = "eurokos_cat"
    # allowed_domains = ["eurokos.lt"]
    start_urls=['https://edostavka.by/']

    # def build_url(self, response, href, name):
    #     href = (href or "").strip()
    #     if href:
    #         return response.urljoin(href)          # relative -> absolute
    #     return response.urljoin(f"/{slugify(name)}/")

        
    # custom_settings = {
    #     "DOWNLOAD_DELAY": 1,
    #     "CONCURRENT_REQUESTS": 1,
    #     "COOKIES_ENABLED": True,

    # # "USER_AGENT": headers["user-agent"],
    #     "FEED_EXPORT_ENCODING": "utf-8",
    #     "ZYTE_API_KEY": "ef9eec76a1304f0b850ecb48b79afc8e",
        
    #     "DOWNLOADER_MIDDLEWARES": {
    #         "model.middlewares.ModelDownloaderMiddleware": 543,
    #     },
    # }
    
    # # custom_settings = {"ROBOTSTXT_OBEY": False, "LOG_LEVEL": "DEBUG"}

    headers={'accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language':'en-US,en;q=0.9',
        'cookie':'eCom_STORE_ID=d8032da3-c1b9-456e-b626-41ce21f8c67b; STORE_ID_V2=d8032da3-c1b9-456e-b626-41ce21f8c67b|False; _dyid_server=8052436393232619350; _cfuvid=W4x_FCYyrjGM_Gp_3Yz6XjG7ZQJzNQfPSsOxeQgAFrU-1796134741.6274006-1.0.1.1-dRKvLFf84bo8fPbuVxIhYHEXAsUxJy.4G7WXWxKRbPg; orderDetailsNotes=; orderDetailsTCs=false; orderHasGoneThroughTrolley=false; brands_store_reset=; _gcl_au=1.1.402294801.1796134744; _dyid=8052436393232619350; BVBRANDID=2d7b6d2f-cba0-42c4-99c6-475be6555742; fs-log-session=08b72895-8256-4752-814c-e5f64f07037c; _ga=GA1.1.867717402.1796134745; _fbp=fb.2.1796134745270.218317841205498967; FPID=FPID2.3.NG8SpBQDYaI5SNpbtVLwlTx4UMPD7E3sVbtxgUSzadY%3D.1796134745; _gtmeec=e30%3D; Region=SI; browser_nearest_store={%22StoreId%22:%22%22%2C%22IsSuccess%22:false}; browser_nearest_store_v2={%22StoreId%22:%22%22%2C%22IsSuccess%22:false}; fs-store-select-tooltip-closed=true; _hjSessionUser_1022592=eyJpZCI6ImQ0OWMyOGQ2LTZlMzEtNTkxNC04NzNjLTNiMDY2OGVmNTU2ZiIsImNyZWF0ZWQiOjE3OTYxMzQ3NDQ4NDgsImV4aXN0aW5nIjp0cnVlfQ==; ABTasty=uid=mx40np7zpnvxecpw&fst=1796134744399&pst=-1&cst=1796134744399&ns=1&pvt=5&pvis=5&th=; FPLC=dqrv4DwHijIxH58sev3TxxsQ68U3jTI70Z7c5ON2t7Th%2F03d0i1HrmwIX3a0kvED6z47ZGx15MP5sQDrkkVI%2FPa50ntC4IR0WZimkV%2BIllgl6r3WhMoX%2BsQxTyheQQ%3D%3D; _dyjsession=yf0exjyz5jb88kd84aaqvd1bkidt9j5e; _dyjsession=yf0exjyz5jb88kd84aaqvd1bkidt9j5e; cf_clearance=ChH7GiiTHr9GUfuBQRAbcSv-lWz6_pbd5DAD_Z9qlteXphWx2U25JhbsoAaP60CX9Joq5wpJXLaXjVjowFkNIj395Tl79PMUIISsTPJRxvwxkZTEOEVfHHj-SgivHToCcIsCQmfYXpJpUVElgykrZi4M7TBH2u29G8WnGH71mppeZyWuE4iLmlNoh0POmMw15JQPfh9LeekeTQ44XEjTWC_g3F4l3Wny5x6qJY6iP49557sHv0YhTrNzmO73qO7jVtX-56EuklMqSRBZyW7PpEq44f72gtHYwKX5ZuFdj49sFac-nCcOg0BAbPvTsUJnKe_edbUXivBf8LStsy5UcnTl1X5UpGq4Ax0qWGSrk8yhWV9HEXrgWdmoEBve; __cf_bm=1ll9E5QDLQ6579346nPqNLYEazKkqTGk9V.TUwnCLMI-1796291763.1942103-1.0.1.1-ZYWUbQltNVmYhShJ3XQcQemuq5dfqp9WPeMC3G0kBY_GYy4gi2gCNlsx6dDp0x0qNhuVE8larbXHE82Hgfrua_kXLzeY2SZ7bcksGIXKqmawxs5hjaB2pQGy9l3yzEzc1tw7bd8EfnowGOIRU.zm3w; _hjSession_1022592=eyJpZCI6IjFmOWU5YjRlLTgzMzQtNDc3OC1hYmUzLTQ4OWFlZTU3YjZmOSIsImMiOjE3OTYyOTE3NjM5MzAsInMiOjAsInIiOjAsInNiIjowLCJzciI6MCwic2UiOjAsImZzIjowLCJzcCI6MH0=; BVBRANDSID=39173e13-3f43-4e8e-80a7-bfccdbbe9bee; _dy_soct=1796292194\u0021\u0021; _ga_8ZFCCVKEC2=GS2.1.s1796291469$o2$g1$t1796292347$j60$l0$h1284491903; fs-user-token=eyJhbGciOiJSUzI1NiJ9.eyJqdGkiOiI1Y2E2OWVmNS1kN2NkLTQ3ZjItODVmMC02NTdiYmJmNDk3NWIiLCJpc3MiOiJvbmxpbmUtY3VzdG9tZXIiLCJzZXNzaW9uSWQiOiIwZGNjY2YzYy1iODllLTQ4MjctODQyNi00YWFlNmM4ODNmY2QiLCJiYW5uZXIiOiJQTlMiLCJmaXJzdE5hbWUiOiJhbm9ueW1vdXMiLCJlbWFpbCI6ImFub255bW91cyIsInJvbGVzIjpbIkFOT05ZTU9VUyJdLCJleHAiOjE3OTYyOTQyMzd9.svYiFeWR_bnVHmYuJyrNuyj5T-CWJ3SWzcSYPGp4RVO08JxMD9r02esgqVMbdvSiHiF-mfWnqTX5R09Ud4070i2-PDg1sSJbJmRMPXFSAa81uHrADjqKuhD9E0bbFcMd_GRw9K9vhEBIakyi8_nH2z2mUdLCX5hByjxEX71ht6olW1hBN3EsraEXdATqxxYqGssBZGk9rEX-eQ6pTjfdHkOA1BKG5rUlizbRrvZieXm-Uqbg132HwkENieGw7Tfnwd03BdPfw5JU7ASIhdWXoY0pza0kY1ptQVb9dV7zpmP4DORMLJesfFniVIPOWgKs4vCjEu4VJkdUaV6nb6Y_TA; refresh_token=6e2cd366aa4674c656d073c42504a540%3A40cd4454908162da4c18eaaa123b7fefb294c7513092cce0fb413a2affe5734365a00f5ea613906e13f99db2dcffbe726e150515b483efa21b97ae797ac34d30aa7ca8693545f748ede4a01cd24ffc603d942392d737654736abdce8ce8771da168650b7e9030c8888d98fe12e03fd8afba234a7767776fd21d9e23e16b9985724a70be72d3fbbd0dcb1ee724e4b7268b06ebbb066ae3f244b243bd86e5b43117fbd251001a2fa8611c8c9750db3643f2b29ec617febddccc71df9c55d757721b76e18294a74fc339c89452e7f180bec6e%3A98b4927c4cf4bd227bf3775716dc9042',
        'priority':'u=0, i',
        'sec-ch-ua':'"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
        'sec-ch-ua-arch':'"x86"',
        'sec-ch-ua-bitness':'"64"',
        'sec-ch-ua-full-version':'"158.0.8127.37"',
        'sec-ch-ua-full-version-list':'"Chromium";v="158.0.8127.37", "Not.A/Brand";v="24.0.0.0", "Google Chrome";v="158.0.8127.37"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-model':'""',
        'sec-ch-ua-platform':'"Windows"',
        'sec-ch-ua-platform-version':'"19.0.0"',
        'sec-fetch-dest':'document',
        'sec-fetch-mode':'navigate',
        'sec-fetch-site':'none',
        'sec-fetch-user':'?1',
        'upgrade-insecure-requests':'1',
        'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36'}
    
    # async def start(self):  # use start_requests() on Scrapy < 2.13
    #     yield scrapy.Request(
    #         "https://www.sweetcare.com/ci/cm/men/body?sc=Accessories%20%26%20Tools_",
    #         headers=self.headers,
        
    #         meta={"handle_httpstatus_all": True,
    #         "zyte_api": {
    #         "browserHtml": True,
    #         # "httpResponseBody": True,
    #         # "httpResponseHeaders": True,
    #     },},
    #     )

    # domain="https://ozon.kz"
    def parse(self, response):
        print("STATUS:", response.url)
        print("LEN:", len(response.body))
        # print(response.text)
        resp_data=response.xpath('.//li[@class="productList-container "]')
        print(resp_data)

        # images=response.xpath('.//ul[@class="glide__slides"]//li[@class="glide__slide"]//img/@src').get()
        # image='|'.join(images)
        # script_data=response.xpath('.//script[@type="application/ld+json"]/text()').get()
        # json_data=json.loads(script_data)
        # # print(json_data)
        # product_data=json_data['@graph']
        # print(product_data)





        # reps_data=responlse.xpath('.//div[starts-with(@class, "tile-root sg")]')
        # for prd_data in reps_data:
        #     product_url=self.domain+prd_data.xpath('.//a/@href').get()
        #     print(product_url)
        # print('-------------------------------------------------------')
        
        # next_page_div=response.xpath('.//div[@id="state-infiniteVirtualPaginator-3618992-default-1"]/@data-state').get()
        # if next_page_div:
        #     jsondata=json.loads(next_page_div)
        #     next_page_url=self.domain+jsondata['nextPage'].split('&paginator')[0].replace('layout_page_index=2','')
        #     print(next_page_url)
        #     yield response.follow(url=next_page_url, callback=self.parse)
