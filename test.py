import requests
import json

api_url = 'https://dummyjson.com/products'

def get_categories(url):
    response = requests.get(url)
    all_products = response.json()['products']

    category_data = {}

    for product in all_products:
        category = product['category']

        if category not in category_data:
            category_data[category] = []

        category_data[category].append(product)

    for category, products in category_data.items():
        file_name = f"{category}.json"

        with open(file_name, 'w') as file:
            json.dump(products, file, indent=4)

    print("Files created successfully!")


get_categories(api_url)