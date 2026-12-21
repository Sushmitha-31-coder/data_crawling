import scrapy
import json
from urllib.parse import urljoin
from ..items import CategoryItem


class GngcaCatSpider(scrapy.Spider):
    name = "gngca_cat"

    site_code = "GNGCA"
    category_table = "GNGCA_Categories"
    
    async def start(self):
        url = "https://cdn.contentful.com/spaces/nvz650yohim6/environments/master/entries?content_type=siteLayout&include=10&limit=1&locale=en-CA"
        
        headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-US,en;q=0.9,en-IN;q=0.8',
            'authorization': 'Bearer od627GQ1IlBgxSPbJblokRMc-szEj7w9zd0kn--GO9Y',
            'origin': 'https://www.gianttiger.com',
            'referer': 'https://www.gianttiger.com/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0',
            'x-contentful-user-agent': 'sdk contentful.js/0.0.0-determined-by-semantic-release; platform browser; os Windows;'
        }
        
        # We do NOT need Playwright for this API call since it's a direct JSON endpoint
        yield scrapy.Request(
            url=url,
            headers=headers,
            callback=self.parse_api,
            dont_filter=True
        )

    domain="https://www.gianttiger.com"
    def parse_api(self, response):
        print(f"Status Code: {response.status}")
        
        try:
            # Parse the API's JSON response body cleanly
            json_data = json.loads(response.text)
            print("Successfully retrieved JSON data!")
            
            # Example: print out the entry keys
            # print(json_data)
            
        except Exception as e:
            print(f"Failed to parse JSON content: {e}")
        
        # Step 1: Create a dictionary of all entries by their unique ID for fast lookup
        entries_by_id = {}
        for entry in json_data.get("includes", {}).get("Entry", []):
            entry_id = entry.get("sys", {}).get("id")
            if entry_id:
                entries_by_id[entry_id] = entry

        print(f"{'Category Name':<30} | {'Category URL':<40} | {'Sub-Cat Name':<30} | {'Sub-Cat URL':<40} | {'Type':<15}")
        print("-" * 165)

        # Step 2: Iterate through entries to find top/mid level menu categories
        for entry_id, entry in entries_by_id.items():
            fields = entry.get("fields", {})
            content_type = entry.get("sys", {}).get("contentType", {}).get("sys", {}).get("id")
            
            # Target elements that contain child links (like menuLv2 or menuLv3 structures)
            if "childLinks" in fields:
                cat_name = fields.get("title") or fields.get("name") or fields.get("internalName", "")
                cat_url = self.domain+fields.get("url", "N/A")
                print('------------------cat data-------------------------')
                print(cat_name)
                print(cat_url)
                category_item = CategoryItem(
                    category_name=cat_name,
                    category_url=cat_url,
                    parent_id=1,
                    category_table=self.category_table,
                    category_level=1,
                    subcategories=[]
                )
                

                
                # Loop through each child link connected to this category
                for child_ref in fields.get("childLinks", []):
                    child_id = child_ref.get("sys", {}).get("id")
                    child_entry = entries_by_id.get(child_id)
                    
                    if child_entry:
                        child_fields = child_entry.get("fields", {})
                        child_type = child_entry.get("sys", {}).get("contentType", {}).get("sys", {}).get("id", "N/A")
                        
                        print('------------sub cat data----------------------------')
                        sub_cat_name = child_fields.get("title") or child_fields.get("name") or child_fields.get("urlLabel", "N/A")
                        sub_cat_url = self.domain+child_fields.get("url", "N/A")
                        print(sub_cat_name)
                        print(sub_cat_url)

                        category_item['subcategories'].append({
                        "category_name": sub_cat_name,
                        "category_url": sub_cat_url,
                        "category_level": 2,
                        "subcategories": [],
                            })
                    
                print(f"SENDING COMPLETED NESTED TREE TO PIPELINE: {category_item['category_name']}")
                yield category_item

                        
                        
                        # Print the structured path configuration row
                        # print(f"{str(cat_name)} | {str(cat_url) | {str(sub_cat_name)} | {str(sub_cat_url)} | {str(child_type):<15}")
