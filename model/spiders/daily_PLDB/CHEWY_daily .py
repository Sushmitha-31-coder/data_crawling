import re
import chompjs
import scrapy
from scrapy.exceptions import CloseSpider

from ...items import DailyItem
from ...database.db import get_connection_pldb
from ...database.site_config import get_site_config, get_conversion_rate


class RetailerDailySpider(scrapy.Spider):
    name = "CHEWY_daily"
    # headers = CfkeProductsSpider.headers


    custom_settings = {
        "ITEM_PIPELINES": {"model.pipelines.RetailerDailyPipeline": 300},
    }

    headers = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'accept-language': 'en-US,en;q=0.9',
    'priority': 'u=0, i',
    'sec-ch-ua': '"Google Chrome";v="155", "Chromium";v="155", "Not(A:Brand";v="24"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'document',
    'sec-fetch-mode': 'navigate',
    'sec-fetch-site': 'none',
    'sec-fetch-user': '?1',
    'upgrade-insecure-requests': '1',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36',
    'cookie': 'device-id=67c6c871-9d57-480b-ab36-5333116bbee3; sid=69b880fe-c501-4a41-8d2d-fcf7dafc735f; x-feature-preview=false; i18next=en; abTestingAnonymousPID=BsFh0dlkQhyU8b2RfdvZkw; pid=Hn8BT91pQTeN_8FzQJX6IA_; _ga=GA1.1.1634775792.1793353016; _mibhv=anon-1793353016637-2841532664_6593; rxVisitor=1793353016864S8B7EPM6CGJATE2ESREKRMLMBE4FMO01; _gcl_au=1.1.4946987.1793353016.-.-.1793353017.1127175366.1793353017.1793353017; cto_bundle=6VmT4V8lMkJ2RE9kaHJBQmIzR2tWS1RodUw0d1JsTDJ0dTZqaVpXSDBhRUVkN1VSQjFiUDBHeks2SlFnRk1uNTY4ZWZaQzRFeE5HdG5HS2daaGJMT0ozTTRSMk9JRXA4b0l0cUhPWjFUdmpFSjAlMkJIUll3Rk5NY3RHWXN1R0olMkJ3ZU02TDZDSkNRUHM4cSUyQiUyQkdXbm4ydDcwMG9yUjJBJTNEJTNE; _tt_enable_cookie=1; _ttp=01M662PT9TK690T3BF5SBVMAS9_.tt.1.1793353017659; _uetsid=73413820d44511f18f77fbaac486732b; _uetvid=734130c0d44511f1aea2e517f194a1c7; _li_dcdm_c=.chewy.com; _lc2_fpi=ec5ecfbe13e6--01m662ptay05ekf7wpbw7p75es; _lc2_fpi_js=ec5ecfbe13e6--01m662ptay05ekf7wpbw7p75es; _fbp=fb.1.1793353017728.642041885795062679; OptanonConsent=isGpcEnabled=0&datestamp=Fri+Oct+30+2026+15%3A06%3A57+GMT%2B0530+(India+Standard+Time)&version=202604.2.0&browserGpcFlag=0&isDntEnabled=0&isIABGlobal=false&hosts=&landingPath=https%3A%2F%2Fwww.chewy.com%2Fiams-proactive-health-minichunks%2Fdp%2F52945&groups=BG36%3A1%2CC0004%3A1%2CC0010%3A1%2CC0011%3A1%2CC0001%3A1%2CC0003%3A1%2CC0002%3A1; _clck=1843s0s%5E2%5Egaq%5E0%5E2494; ajs_anonymous_id=6546b663-431c-4d49-8068-0e96f3f6e5d0; _li_ss=CgA; _bti=%7B%22app_id%22%3A%22chewy-prod%22%2C%22bsin%22%3A%227HOI8S5yxMxNE4KXZ5D%2BHFiqaDHXOOmeD5E0uyptbMUXaYWYyyfC9m51LZBKGGGHw4usqd9jkfdFFrTjKNK9Gg%3D%3D%22%2C%22external_ids%22%3A%7B%22zync%22%3A%227f18619a-24cd-46d6-96d7-5e58ca9ad9a4%3A1789452214.2819445%22%7D%2C%22is_identified%22%3Afalse%2C%22known_to_zeta%22%3Afalse%7D; _pin_unauth=dWlkPU4yRXpaREZtT0RBdE56a3pPUzAwTkRZMkxUa3hZV0l0TnpRellXTTBPRGs1TldSaw; dtCookie=v_4_srv_21_sn_7PRBDIAGSU9SQRNBFPC2UNK9ILF7N7HI_app-3A7077613abb396c51_1_ol_0_perc_100000_mul_1_rcs-3Acss_0; ttcsid_C1HISTK8PMMOGUUNBU60=1793357020525::zCBXbLCh2e4gxKpkopUy.2.1793357078389.0; ttcsid=1793357019736::qVWMwQDbCUsXqQyeW24e.2.1793357078389.0::1.58632.0::128827.26.1259.260::56541.39.0; _clsk=besmxi%5E1793358304875%5E16%5E1%5En.clarity.ms%2Fcollect; bm_lso=6FA1E8916F4DB91019567EFC13F21116AD0D4573126AB10BE0477882DD28A554~YAAQ1UvSF7og+oOhAQAAKR98jAnUViZ+WzOMnOLluMhPEOGrzNgbaXhylh1ER8efzeqmBAPnDzjPFaCIbzXHUAGOfKKd/dosDRced30n+qvnquVWeQ5oSBK4R+cMKM0OaaUCFYZZhDRP7cJrJTp5e8A7SUl/DXssWFW3T7HU90mhgyiH4Uf2x3wSrH3iuAVR33Ru7ldhTKwCPj15harcUITWtbRtnGKOxdtUGNct2Ymqk1TN8ghtkPcJdojCmRbW6dtyLpVaVRC1qFV3oPtNYyn4VYe+UKM38kw+0ztz2XwiP8RDyWiv9zqoiUEPjdLv//FW1ZQH7XOjEB+RQYVObPxnODR2+ZfEDh2bXZxJlI+xJXivJShzed3kJfFej8UC81f+ppLDetDp23SxEuHp8thQLmSwiEwkmka4tBdHrjqGZDKkt/wDmblxYJdje3zcIH8S8UJTtZt5vwXSpWa2QVvhAU4CHOfvVs580ORBataYMVI=~7~1793358307229; KP_UIDz-ssn=02rh0cyMfGuCbKlO8ujIBilIIMyvvZoOQzePBjR5IXLRGsVSgbxJaCkqnh0sQPYxx025KOmXajP3cmEIxHvoUfhN9th6IyijGP1mdHlfjKaDzi9xFco3PHcZuoT4v0o1dn6B6EFGqVGRZKZ0Ag5kKvp4uKgsiARTB3d428; KP_UIDz=02rh0cyMfGuCbKlO8ujIBilIIMyvvZoOQzePBjR5IXLRGsVSgbxJaCkqnh0sQPYxx025KOmXajP3cmEIxHvoUfhN9th6IyijGP1mdHlfjKaDzi9xFco3PHcZuoT4v0o1dn6B6EFGqVGRZKZ0Ag5kKvp4uKgsiARTB3d428; bm_so=2EB2D37F5CB4D9C9781A2C7D2CC1A9F698F82DAFD6C37DEC148F113FC2554538~YAAQ1UvSF4wi+oOhAQAA4CR8jAnjSvNEufUVZIYEELe961fI7pplGjaSBJCJOFfmCM2foP979PE0EH5F5zZbt663W9X0n8Otv3/guiS+rdSAxn5CVM2h7SuwYanjRoLWf06HAcM+bLiTvb0FMcMc7JImhdilKDVtZ/4Ck6y6OMxw4i6AkYBnB7/5Cx7LfoS2mNrvr1R5w5ZuKXssk20eLlOwNCSnYgr6R5FSry/DoS1t7W5AVCgMmnnJ3gUZ5IgbJvJGTayX/8Cls/MadEf6Qw0epxL8vzv+KDeD8o8G7waNGcH+Nmk0wVckp+dOwcCWQ28PjJ0GeyM3rbitd//NF7OKCnC+l/hENHlh3LMB1LfpXI6j/VzA3s6IaeWVV/YV/aJai180W/QN+YRmmw6eeNwzBBuFo9qHlmcAN+Oj/NNe3Qbj2wO+m3WBeGHCN0MZubfEg2bRzeJC8zqVYHoNg+MaaaVDHb+BHR5XY3La3NLYSis=~7; bm_s=YAAQ1UvSF7gk+oOhAQAA9Cp8jAa4opvoifbUyTd2QYcJYcDbPm4LM3I4PCAnh4sdQk/9dHeID3pjs6CC5gQ5pLfFfGNGvcUv+RZke7erLgbFxx9npeI80aw0lHmLUiHoxv16912YXip7ptOcr6hnBTWNXcnwzt2H1+O08Nik34ZaEB3vZfGpjXFUrW8e48mlUMpK0RAF6E0eqiDzaRf053rPVQK3Iv0Dbtwfb7mzep2Zsr7f5Hy8YnAJl//62XvUwD4M2s58ENj0WVS8Uy/nJrRCTtSYXNF44W9yH37RWcTJn5G5z2+gL3mM211lgCDK/CFXVBb+GwK1Qo48PYuUi5nI3FT+QPyZ10zi8gJNgVZTWsJhlQlntFMb3XiktJnFWD6GLzwHmXSWfvlY9grKzNTzRE8AlEmkrVmqQbZ6GtOmeL4l3SCXnuWRBHVItVUaJEcPee1feiYJTxfa533PL+aEEj8QJs5HqR2KTL5qXsIjCA9UsZ6V0DrMXMjQlyBaMkMnsZUzAld7Mfq9xhA98k8x7aSIGTwrzOxmG/v8ljDHTmZBwp9OilS+dSIixFXZaKV53BmDVDgzz65Zx6W81jvWyAMdYyR0RsA/eADCCTJcXIyWPDU0v6B5jkXSzCvoiAAVsj44SGPXbGnptNljldZxl2+Dlu6sBO6DA1U3xyLJ7MYt72mSeNNMSBlEwkMxBQ4EBXZ9zGfdFVPqvgaekfMk0W0mFuRoYPVTRSnN0GBKFxhac77Mizt9OZJMvlSNN0waZ7vxOdHXr2AIzOnV9igPP8Kcxky2czxDEC5CdU0SwMvaH0ATr/3m6dUlk0K0ctnCipgtiMxjiQh/YoOjEmmk5eUyYKQM+vqAdQIasAYF5ytZVKARxXS5D5ALaCp+8ktSXpQ3MQzqcDyn3Ou9T1DDH8Y3Y2tOMdCEUeH9EI5904Lc9tZcdTuoQFFeJv4AFSEOo8ZH7vv/TxtZHMUAX7rGKZ/Pd2UujtLQec5oGApr+A54OVuzbXSgx5ElIsIGEDumRuKC65ig28AHaB3k9Z+41DyoDRXszL+2TKPi8jioOcYPBFRPnEj/cw5QPuhvawINlqsJsg3N9OQ=; forterToken=ac78c63b4a684ae4b3e742258ae24203_1793358309232__UDF43_23ck_; pageviewCount=2; fpGetInitStatus=SuccessfulResponse; akaalb_chewy_ALB=1793358913~op=chewy_com_ALB:www-chewy-use2|~rv=39~m=www-chewy-use2:0|~os=43a06daff4514d805d02d3b6b5e79808~id=b216b10396e8cbb9d9029c6270bdb42c; _ga_GM4GWYGVKP=GS2.1.s1793357021$o2$g1$t1793358313$j55$l0$h2060470513; _rdt_uuid=1793353016689.8c58bcce-722a-49f8-bd65-2a92701c1b0e; rxvt=1793360113758|1793356623669; dtPC=21$558313557_61h10vHNHAHKHMRWNJHFTTSNUNRRJGCDRMPCTK-0e0; fpPostInitStatus=UnsuccessfulResponse; dtSa=false%7Cxhr%7C10%7Cfetch%7Cfetch%7C1793358313756%7C558313557_61%7Chttps%3A%2F%2Fwww.chewy.com%2Fiams-proactive-health-minichunks%2Fdp%2F52945%7C%7C%7C%7C',
        }   



    # Only the daily pipeline runs for this spider (the products pipeline is skipped).
    # Project package name is taken from this module's path, so nothing to edit.
    custom_settings = {
        "ITEM_PIPELINES": {f"{__name__.split('.')[0]}.pipelines.RetailerDailyPipeline": 300},

        # ---- sleep between product URLs ----
        "DOWNLOAD_DELAY": 3,                    # seconds to wait between requests
        "RANDOMIZE_DOWNLOAD_DELAY": True,       # waits 0.5x-1.5x of the delay (1.5-4.5 s)
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,    # one URL at a time so the delay applies to each
    }

    PRODUCT_TABLE = "Product_Update"
    HISTORY_TABLE = "ProductPrice_Update"
    MAX_PRICE_DIFF_PERCENT = 1000     # skip if price changed by 1000% or more

    @staticmethod
    def to_float(price_text):
        """'$19.48' -> 19.48 ; None / '' -> None"""
        if not price_text:
            return None
        cleaned = re.sub(r"[^0-9.]", "", price_text)
        try:
            return float(cleaned)
        except ValueError:
            return None
 
    def debug_autoship(self, response, pid):
        """Shows what the raw response really contains (only runs when prices are missing)."""
        html = response.text
        print("---------- AUTOSHIP DEBUG ----------")
        print("html length:", len(html), "| status:", response.status)
        print("has autoship-selector div:", 'data-testid="autoship-selector"' in html)
        print("has 'Autoship' text:", "Autoship" in html)
        print("has 'kib-product-price':", "kib-product-price" in html)
        print("title:", response.xpath("//title/text()").get())
        hits = re.findall(r'"([A-Za-z_]*(?:[Aa]utoship|[Ff]tas|[Ss]ubscri)[A-Za-z_]*)"\s*:\s*("?[\d.]+"?)', html)
        print("autoship-like keys in scripts:", hits[:15])
        fname = f"debug_chewy_{pid}.html"
        # with open(fname, "w", encoding="utf-8") as f:
        #     f.write(html)
        # print("saved raw html to:", fname)
        # print("------------------------------------")
 
    async def start(self):
        print("######## START REQUESTS ########")
 
        site_id = 800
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
 
        # ---- prices from the Autoship card -----------------------------------
        #   "$16.97 First Time Autoship Price"  (this order)
        #   "$18.96 Autoship Price"             (future orders)
        first_time_price = autoship_price = None
        for block in response.xpath(
                '//div[@data-testid="autoship-selector"]//div[@data-testid="kib-product-price"]'):
            label = " ".join(block.xpath(
                './/span[@class="kib-product-price__label"]//text()').getall())
            amount = block.xpath(
                'concat(.//span[@class="kib-product-price__dollars"], ".", '
                './/span[@class="kib-product-price__cents"])').get()
            value = self.to_float(amount)
            if "First Time" in label:
                first_time_price = value
            elif "Autoship Price" in label:
                autoship_price = value
        print("first_time_autoship_price:", first_time_price, "| autoship_price:", autoship_price)
 
        if first_time_price is None and autoship_price is None:
            self.debug_autoship(response, pid)
 
        # current price = first-time autoship price (falls back to the autoship price)
        # regular price = autoship price (only when both exist)
        current = first_time_price if first_time_price is not None else autoship_price
        gen_price = f"{current:.2f}" if current is not None else ""
        usd_price = round(usdequal * current, 2) if current else 0
 
        reg_price = reg_usd = None
        if first_time_price is not None and autoship_price is not None:
            reg_price = f"{autoship_price:.2f}"
            reg_usd = round(usdequal * autoship_price, 2)
 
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
 