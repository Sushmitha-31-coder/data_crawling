# # pip install firecrawl-py pydantic
# from firecrawl import Firecrawl
# from pydantic import BaseModel
# from typing import List
# import json

# app = Firecrawl(api_key="fc-d1e5da25b51b4d61aad895b20461b511")

# # pip install firecrawl-py pydantic
# from firecrawl import Firecrawl
# from pydantic import BaseModel
# from typing import List
# import json



# class Review(BaseModel):
#     reviewer: str
#     rating: float
#     title: str
#     date: str
#     body: str
#     verified_purchase: bool

# class Reviews(BaseModel):
#     reviews: List[Review]

# # Clean URL: the long tracking query string isn't needed
# url = "https://www.amazon.com/dp/B008OMU9RA"

# result = app.scrape(
#     url,
#     formats=[{
#         "type": "json",
#         "schema": Reviews.model_json_schema(),
#         "prompt": "Extract all customer reviews shown on the page.",
#     }],
#     only_main_content=False,   # reviews can sit outside the "main" block
#     wait_for=3000,             # let dynamic content load
# )

# data = result.json
# print(json.dumps(data, indent=2))

# with open("reviews.json", "w") as f:
#     json.dump(data, f, indent=2)