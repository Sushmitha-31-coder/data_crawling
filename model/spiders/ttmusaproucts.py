import scrapy

class TtmusaprouctsSpider(scrapy.Spider):
    name = "ttmusaproucts"
    start_urls = ["https://www.tomthumb.com/shop/aisles/beverages/coffee.html?sort=&page=1&loc=2574"]

    # custom_settings = {
    #     'ROBOTSTXT_OBEY': False,
    #     'DOWNLOADER_MIDDLEWARES': {
    #         'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
    #     }
    # }

    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'en-US,en;q=0.9,en-IN;q=0.8',
        'cache-control': 'max-age=0',
        'cookie': 'fs-log-session=810144c2-fe49-4783-b37f-0cd55d25c125; eCom_STORE_ID=d8032da3-c1b9-456e-b626-41ce21f8c67b; STORE_ID_V2=d8032da3-c1b9-456e-b626-41ce21f8c67b|False; _dyid_server=-2823756724051849238; _dyjsession=tq563txun6kh84e4bphnpkxezwjz14li; _cfuvid=LZj4W2ieGhwjEWICs1_MNsbsHBL0Pgg.jeIHQ4Z4qlc-1791283177.548402-1.0.1.1-ToYC3jOMhYfBDzKZP0WUK.CEDM.l6klxeiluUr_Gcdw; _dyjsession=tq563txun6kh84e4bphnpkxezwjz14li; brands_store_reset=; _dyid=-2823756724051849238; BVBRANDID=cdcc2776-99c7-4058-957a-02a69d2e7617; _gcl_au=1.1.932573725.1791283181; _fbp=fb.2.1791283181061.543081590133595771; _hjSession_1022592=eyJpZCI6ImY4YjFlY2I1LWIwYmUtNDM1Zi05MWM0LTIwNmE5NWM0MjNkNyIsImMiOjE3OTEyODMxODExOTMsInMiOjAsInIiOjAsInNiIjowLCJzciI6MCwic2UiOjAsImZzIjoxLCJzcCI6MH0=; _ga=GA1.1.1085940637.1791283182; FPID=FPID2.3.Afl2IEZUJFHvEXJ5%2FG5gsq6O6S1hLO%2BYWruofkhogu0%3D.1791283182; FPLC=XBfVgyDBwevU9OJZ9IkqM5np29pNj%2B7sSxNcs3up%2FpZjZX3Z3vW5xXpkAtd4bOMrGAKwZZqewfKCq%2FgHbrY2dMdumQRGur0E5vYCe%2FsrV6PyRMcqj4CT9%2F1SuP3Ivw%3D%3D; _gtmeec=e30%3D; Region=NI; _hjSessionUser_1022592=eyJpZCI6ImY1YzRiMjBmLTBjNWUtNWE4MS1hMDkwLTI0NjM3YzYyOWQ2NiIsImNyZWF0ZWQiOjE3OTEyODMxODExOTIsImV4aXN0aW5nIjp0cnVlfQ==; browser_nearest_store={%22StoreId%22:%22%22%2C%22IsSuccess%22:false}; browser_nearest_store_v2={%22StoreId%22:%22%22%2C%22IsSuccess%22:false}; fs-store-select-tooltip-closed=true; cf_clearance=NNwpJ0TRuLvXIKN5lj0bCaZJv8Kx.mskPXTacnbCgtk-1791285327-1.2.1.1-q1IBHYiyg5QiW6kFnStGm8yZRht3iITPjDr0Ra0nEZNcphkuaUiKu2YY_mAKabFvgLzwZfDSZliZnNmSqQln3YZXuFaGvoU.swSoMovBBvJ17RogniUAknEV.wiksV1TbRHmsr1VjID5B37FLgfMFjzdz_6QHTrJKKStO8ma5mhs66i0.YcDdfutMAUd4lx.zaWgLD.Vr86LyvD5VnHADKljO5u2dM7UbtNoci2TUfqID0GslDUplMKMCEd8vMlpTSLSTEsxkyNOA_0xJ3wZ1PtH1p7YhXZURMk6BZbfzY_EY9bEmCO2Qw0TIDohLOkOHrJYxDwyNZ6fiTgzGBWty.t.a7KlA0fVN5LudvIQ2wh5ILKIbXPK_OUKNJV9YrjncZt8MTSD_Z1De7ON7YtvkhgCrFRy.W0R_qHxYU1Fz9l_ovTsnFe.VW4AnzBsp9dszsR1CkmkSeyOFmGtl0FTMhTIRB.xkYp4anhT7Fp8VCuVImtfNJ8Di82hNrs0ADFE8KG9xNOzJgVNGq9Lx7eX2A; __cf_bm=6Q8sn7KDHaRKMCDsmZNDR7NA.Rd1.3uafEkS9pSOk.I-1791285327.2333956-1.0.1.1-eFlwzGzQmbTCJQZSXpy_dqWPU8gnDfiLIL5Z9ioQvQgqEdEWepBCU8HcUbZKirv1wq6Y9PjtfZzWCg7RXlO5ZF33BkUMXEikWCUE4AIUFC145R09SzQweWqUY3LO6KA2rrFr1XaScH2nSp3ZchdaKw; _dy_soct=1791285329\u0021\u0021; BVBRANDSID=452192d6-9752-4a0a-ae20-c80b8c4312e7; fs-user-token=eyJhbGciOiJSUzI1NiJ9.eyJqdGkiOiJkZTRiYzM0My1hYTVlLTQ4MTYtOGRhNS1iNzMyMTNhNTdiODYiLCJpc3MiOiJvbmxpbmUtY3VzdG9tZXIiLCJzZXNzaW9uSWQiOiIxNTU2YjIwYS1lMzJiLTQ2ZmMtYWQzOC00NzQ4NWU1NmQxNjYiLCJiYW5uZXIiOiJQTlMiLCJmaXJzdE5hbWUiOiJhbm9ueW1vdXMiLCJlbWFpbCI6ImFub255bW91cyIsInJvbGVzIjpbIkFOT05ZTU9VUyJdLCJleHAiOjE3OTEyODc0OTh9.pQoOtSWZZC12UO7zUrirqb1Ie0oQ7SE1Pr1DH8HoU9uRT0eK7xDJX_MoM7-drO6i64n36PYG5NFAV4EfMm7kRiUqa6RJYkAVDoLZ9jN6v5DI4ho_cbYbAkGxcl1vUdPADAIOPPKeAI8UOpvN43Oj4nsX35i6evGR74q7eiQA2d8FbZU7gKiNlegkJ1DRmclbiN0ww5WhdPtNLFYUY3Dx961OCm_izBIBh_6z4bdq4KR4DXZ9LFjO7lCbjyAUR5EPxOdZATAolkM6wTDyctToK1IFHI4ZDEhnFekDAx68P4VqB-yDpoWsXfu4VgTUh3xnFvVn3U82wXjJ9ISYG8LM2A; refresh_token=eb934d9cf6c5804e1f8e28d950d2d690%3A5c4e98e18a83d6c06916d1e449eafc6fd641f3a95f09c7fee817e4e25d47890bd52dd2559d289e6c33944fc2a787ba83f7792576d650e9129403244f98663541299b914d117cfb8e1d96f27c811c9a5a9890e18323751d5d6be9ec8bee81668321%3Af0133fee601ee7f9b9703aababfb5dee; ABTastySession=mrasn=&lp=https%253A%252F%252Fwww.paknsave.co.nz%252Fshop%252Fcategory%252Fbakery%252Fburger-buns-rolls--garlic-bread; ABTasty=uid=26xqhha73p0f77qp&fst=1791283180266&pst=-1&cst=1791283180266&ns=1&pvt=9&pvis=9&th=; _ga_8ZFCCVKEC2=GS2.1.s1791283181$o1$g1$t1791285704$j54$l0$h1551251590',
        'priority': 'u=0, i',
        'referer': 'https://paknsave.co.nz?__cf_chl_tk=Hgpc0zntEpcm3RmlmhE_hNZ3nxHTpVvQxLU4zuYqoik-1791285323-1.0.1.1-avUonzJXh3naImw_ds8gjbBn0Dx1L.qqo9BcbIN4yzI',
        'sec-ch-ua': '"Chromium";v="154", "Microsoft Edge";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-arch': '"x86"',
        'sec-ch-ua-bitness': '"64"',
        'sec-ch-ua-full-version': '"154.0.4258.37"',
        'sec-ch-ua-full-version-list': '"Chromium";v="154.0.8037.58", "Microsoft Edge";v="154.0.4258.37", "Not A(Brand";v="99.0.0.0"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-model': '""',
        'sec-ch-ua-platform': '"Windows"',
        'sec-ch-ua-platform-version': '"19.0.0"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'same-origin',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0'
    }

    custom_settings = {
        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "COOKIES_ENABLED": True,

    # "USER_AGENT": headers["user-agent"],
        "FEED_EXPORT_ENCODING": "utf-8",
        "ZYTE_API_KEY": "4aedf7271b094e2eba18ba9c2ab87eda",
        "DOWNLOADER_MIDDLEWARES": {
            "model.middlewares.ModelDownloaderMiddleware": 543,
        },
    }
    def parse(self, response):
        print(response.text)
        # Always fetches the correct URL from the request metadata hook
        # passed_url = response.meta.get('target_url')
        
        # print(f"Passed Request URL: {passed_url}")
        # print(f"Actual Response URL: {response.url}")
        # print(f"Status Code: {response.status}")
