# import json
# import re
# from typing import List

# from firecrawl import Firecrawl
# from pydantic import BaseModel

# import scrapy
# import json
# import pyodbc
# import re
# import sys
# from model.database.db import get_connection
# from model.database.site_config import get_site_config

# CATEGORIES = ["Instant noodles", "ready meals", "soups", "bouillon"]


# def get_category_urls(site_id=955):
#     site = get_site_config(site_id)
#     product_table = site["product_table"]

#     # one "?" placeholder per category -> safe parameterized IN (...)
#     placeholders = ",".join("?" * len(CATEGORIES))
#     sql = f"""
#         SELECT ProductID, ProductURL
#         FROM {product_table} WITH (NOLOCK)
#         WHERE ProductURL IS NOT NULL
#           AND ProductURL != ''
#           AND CategoryName IN ({placeholders})
#     """

#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute(sql, CATEGORIES)
#     rows = cursor.fetchall()
#     cursor.close()
#     conn.close()
#     return [(r[0], r[1]) for r in rows]


# def clean_amazon_url(url):
#     """Reduce long tracking URLs to https://www.amazon.com/dp/<ASIN>."""
#     m = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", url)
#     return f"https://www.amazon.com/dp/{m.group(1)}" if m else url


# class Review(BaseModel):
#     reviewer: str
#     rating: float
#     title: str
#     date: str
#     body: str
#     verified_purchase: bool


# class Reviews(BaseModel):
#     reviews: List[Review]


# app = Firecrawl(api_key="fc-d1e5da25b51b4d61aad895b20461b511")

# all_results = []
# for product_id, url in get_category_urls():
#     url = clean_amazon_url(url)
#     try:
#         result = app.scrape(
#             url,
#             formats=[{
#                 "type": "json",
#                 "schema": Reviews.model_json_schema(),
#                 "prompt": "Extract all customer reviews shown on the page.",
#             }],
#             only_main_content=False,
#             wait_for=3000,
#         )
#         all_results.append({
#             "product_id": product_id,
#             "url": url,
#             "reviews": result.json.get("reviews", []),
#         })

#         print(all_results)
#         print(f"OK  {product_id} {url}")
#     except Exception as e:
#         print(f"ERR {product_id} {url}: {e}")

# # with open("reviews.json", "w", encoding="utf-8") as f:4
# #     json.dump(all_results, f, indent=2, ensure_ascii=False)