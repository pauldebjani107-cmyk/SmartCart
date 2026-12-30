
import os
import re

from dotenv import load_dotenv
from apify_client import ApifyClient

load_dotenv()

APIFY_TOKEN = os.getenv("APIFY_TOKEN")
PINCODE = os.getenv("SMARTCART_PINCODE", "700099")

LATITUDE = float(os.getenv("SMARTCART_LATITUDE", "22.49545"))
LONGITUDE = float(os.getenv("SMARTCART_LONGITUDE", "88.40171"))

ACTOR_ID = "quickcommerceapi/quickcommerce-prices"

PLATFORMS = [
    "BlinkIt",
    "Zepto",
    "Swiggy",
    "BigBasket"
]


def normalize_quantity(value):

    if not value:
        return None

    text = str(value).lower().strip()

    match = re.search(
        r"(?:(\d+(?:\.\d+)?)\s*[x×]\s*)?"
        r"(\d+(?:\.\d+)?)\s*"
        r"(kg|kgs|g|gm|gms|gram|grams|"
        r"l|ltr|litre|litres|liter|liters|ml)",
        text
    )

    if not match:
        return None

    multiplier = float(match.group(1) or 1)
    amount = float(match.group(2))
    unit = match.group(3)

    if unit in ["kg", "kgs"]:
        return ("g", amount * multiplier * 1000)

    if unit in ["g", "gm", "gms", "gram", "grams"]:
        return ("g", amount * multiplier)

    if unit in ["l", "ltr", "litre", "litres", "liter", "liters"]:
        return ("ml", amount * multiplier * 1000)

    if unit == "ml":
        return ("ml", amount * multiplier)

    return None


def fetch_prices(search_query):

    if not APIFY_TOKEN:
        raise ValueError("Apify token missing. Check your .env file.")

    if not search_query.strip():
        raise ValueError("Please enter a product name.")

    client = ApifyClient(APIFY_TOKEN)

    run_input = {
        "mode": "search",
        "queries": [search_query],
        "platforms": PLATFORMS,
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "pincode": PINCODE,
        "maxResultsPerPlatform": 3
    }

    run = client.actor(ACTOR_ID).call(
        run_input=run_input
    )

    if not run:
        raise RuntimeError("Apify did not return a run.")

    dataset_id = run.default_dataset_id

    if not dataset_id:
        raise RuntimeError("No result dataset was returned.")

    raw_items = list(
        client.dataset(dataset_id).iterate_items()
    )

    results = []

    for item in raw_items:

        if item.get("status") != "ok":
            continue

        price = item.get("price")

        if price is None:
            continue

        results.append({
            "platform": item.get("platform"),
            "name": item.get("name"),
            "brand": item.get("brand"),
            "quantity": item.get("quantity"),
            "price": price,
            "mrp": item.get("mrp"),
            "available": item.get("available"),
            "delivery_eta": item.get("deliveryEta"),
            "product_url": item.get("url"),
            "image_url": item.get("imageUrl"),
            "product_id": item.get("productId"),
            "scraped_at": item.get("scrapedAt"),
            "pincode": item.get("pincode")
        })

    requested_quantity = normalize_quantity(search_query)

    priced_results = [
        row for row in results
        if row["available"] is not False
        and requested_quantity is not None
        and normalize_quantity(row["quantity"]) == requested_quantity
    ]

    cheapest = None

    if priced_results:
        cheapest = min(
            priced_results,
            key=lambda row: float(row["price"])
        )

    return {
        "query": search_query,
        "pincode": PINCODE,
        "location": "Kolkata, West Bengal",
        "results": results,
        "cheapest": cheapest,
        "result_count": len(results)
    }
