"""Quick manual check of the REST API. Run the server first, then: python try_api.py"""
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


_, t = call("POST", "/api/eval/token", {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500})
token = t["token"]
status, data = call("GET", "/api/restaurants?veg=1&max_price=300&max_eta=60", token=token)
print("search:", status, len(data["restaurants"]), "restaurants")
print("menu R001:", call("GET", "/api/restaurants/R001/menu", token=token)[0])
print("add D0001 x2:", call("POST", "/api/cart/items", {"dish_id": "D0001", "quantity": 2}, token))
status, pv = call("POST", "/api/orders/preview", token=token)
print("preview:", status, pv)
print("wrong id:", call("POST", "/api/orders", {"confirmation_id": "nope"}, token))
status, order = call("POST", "/api/orders", {"confirmation_id": pv["confirmation_id"]}, token)
print("placed:", status, order["order_id"], order["status"])
print("again with same id:", call("POST", "/api/orders", {"confirmation_id": pv["confirmation_id"]}, token))