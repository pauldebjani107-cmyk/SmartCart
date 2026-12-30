
from api_service import fetch_prices

try:

    print("Searching for Amul Taaza Milk 1 L...")
    print("Location: PIN code 700099")
    print("Please wait while the API fetches prices.\n")

    data = fetch_prices("amul taaza milk 1l")

    print("PRODUCT SEARCH:", data["query"])
    print("PIN CODE:", data["pincode"])
    print("TOTAL RESULTS:", data["result_count"])
    print("-" * 55)

    for product in data["results"]:

        print("Store:", product["platform"])
        print("Product:", product["name"])
        print("Brand:", product["brand"])
        print("Quantity:", product["quantity"])
        print("Price: ₹", product["price"])
        print("Available:", product["available"])
        print("Delivery ETA:", product["delivery_eta"])
        print("Product link:", product["product_url"])
        print("-" * 55)

    cheapest = data["cheapest"]

    if cheapest:
        print("\nLOWEST RETURNED PRICE")
        print("Store:", cheapest["platform"])
        print("Product:", cheapest["name"])
        print("Quantity:", cheapest["quantity"])
        print("Price: ₹", cheapest["price"])
    else:
        print("\nNo available priced products were returned.")

except Exception as error:

    print("\nAPI TEST FAILED")
    print("Reason:", error)
