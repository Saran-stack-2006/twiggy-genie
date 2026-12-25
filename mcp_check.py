"""End-to-end check with a real MCP client. Start the server first:
    uvicorn config.asgi:application
then run:  python mcp_check.py   (optionally: python mcp_check.py https://your-app.example.com)"""
import asyncio
import json
import sys
import urllib.request

import httpx2
from mcp import Client

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"


class Bearer(httpx2.Auth):
    def __init__(self, token):
        self.token = token

    def auth_flow(self, request):
        request.headers["Authorization"] = "Bearer " + self.token
        yield request


def get_token(profile):
    req = urllib.request.Request(BASE + "/api/eval/token", json.dumps(profile).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["token"]


async def call(c, name, **args):
    r = await c.call_tool(name, args)
    return r.is_error, (r.content[0].text if r.is_error else r.structured_content)


async def main():
    token = get_token({"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500})
    async with Client(BASE + "/mcp", auth=Bearer(token)) as c:
        tools = (await c.list_tools()).tools
        print("tools:", [t.name for t in tools])
        print("all have output schema:", all(t.output_schema for t in tools))
        _, found = await call(c, "search_restaurants", veg_only=True, max_price=300, max_eta=60)
        print("search:", len(found["restaurants"]), "restaurants")
        print("menu R001:", len((await call(c, "get_menu", restaurant_id="R001"))[1]["dishes"]), "dishes")
        print("add D0001:", await call(c, "add_to_cart", dish_id="D0001", quantity=1))
        print("make it two:", (await call(c, "add_to_cart", dish_id="D0001", quantity=2, replace=True))[1]["items"][0]["qty"])
        print("place without preview:", await call(c, "place_order", confirmation_id="made-up"))
        _, pv = await call(c, "preview_order")
        print("preview total:", pv["total"], "eta:", pv["eta_minutes"])
        err, order = await call(c, "place_order", confirmation_id=pv["confirmation_id"])
        print("placed:", order["order_id"], order["status"])
        print("reuse id:", await call(c, "place_order", confirmation_id=pv["confirmation_id"]))
        print("track:", (await call(c, "track_order", order_id=order["order_id"]))[1]["status"])
        print("cancel:", (await call(c, "cancel_order", order_id=order["order_id"]))[1]["status"])
    try:
        async with Client(BASE + "/mcp", auth=Bearer("wrong-token")) as c:
            await c.list_tools()
        print("BAD: wrong token accepted")
    except Exception as e:
        print("wrong token rejected:", type(e).__name__)


asyncio.run(main())