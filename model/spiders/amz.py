import scrapy


class AmzSpider(scrapy.Spider):
    name = "amz"
    # allowed_domains = ["amazon.com","www.hypermax.com.jo"]
    # start_urls = ["https://www.gopuff.com/p/barefoot-chardonnay-1-5l/p10501"]

    headers = {
       'Accept':'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Service-Worker-Navigation-Preload':'true',
        'Upgrade-Insecure-Requests':'1',
        'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0',
        'sec-ch-ua':'"Chromium";v="154", "Microsoft Edge";v="154", "Not A(Brand";v="99"',
        'sec-ch-ua-mobile':'?0',
        'sec-ch-ua-platform':'"Windows"'
    }
    async def start(self):
        url="https://www.shoppster.rs/p/6500595"
        yield scrapy.Request(url, headers=self.headers,callback=self.parse)

    def parse(self, response):
        print(response.text)
        # resp=response.xpath('.//div[@class="ProductPod_content__X_p_H"]')
        # # print(resp)
        # for url in resp:
        #     prd_url=url.xpath('.//a/@href').get()
        #     print(prd_url)