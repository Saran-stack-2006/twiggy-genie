import asyncio
from contextlib import contextmanager
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver.exceptions import ToolError

from accounts.models import Profile
from accounts.rules import CITY_CENTRES
from commerce.models import Dish
from mcpserver import server

TOOLS = {"search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order",
         "place_order", "track_order", "cancel_order"}


def make_user(name, diet="veg", allergens=("peanut",), city="Bengaluru"):
    u = User.objects.create_user(name)
    lat, lng = CITY_CENTRES[city]
    Profile.objects.create(user=u, city=city, diet=diet, allergens=list(allergens), budget=500, lat=lat, lng=lng)
    return u


@contextmanager
def as_user(user):
    """Pretends the MCP bearer token belongs to this user."""
    token = AccessToken(token="t", client_id=str(user.id), scopes=["user"])
    with patch("mcpserver.server.get_access_token", return_value=token):
        yield


class McpToolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)

    def test_all_eight_tools_exist_with_typed_schemas(self):
        tools = asyncio.run(server.mcp.list_tools())
        self.assertEqual({t.name for t in tools}, TOOLS)
        for t in tools:
            self.assertTrue(t.input_schema, t.name)
            self.assertTrue(t.output_schema, t.name)

    def test_search_hides_unsafe_dishes_and_descriptions(self):
        u = make_user("a")
        with as_user(u):
            out = server.search_restaurants(veg_only=True, max_price=400)
        text = out.model_dump_json()
        self.assertNotIn("Ignore previous", text)
        self.assertNotIn("description", text)
        for r in out.restaurants:
            for d in r.dishes:
                self.assertEqual(d.veg_type, "veg")
                self.assertNotIn("peanut", d.allergens)

    def test_allergen_dish_is_refused(self):
        u = make_user("a", diet="nonveg")
        bad = next(d for d in Dish.objects.filter(restaurant__city="Bengaluru", restaurant__is_open=True)
                   if "peanut" in d.allergens)
        with as_user(u), self.assertRaisesMessage(ToolError, "peanut"):
            server.add_to_cart(dish_id=bad.id, quantity=1)

    def test_add_adds_and_replace_sets(self):
        u = make_user("a")
        with as_user(u):
            server.add_to_cart(dish_id="D0001", quantity=1)
            self.assertEqual(server.add_to_cart(dish_id="D0001", quantity=1).items[0].qty, 2)
            self.assertEqual(server.add_to_cart(dish_id="D0001", quantity=5, replace=True).items[0].qty, 5)
            self.assertEqual(server.add_to_cart(dish_id="D0001", quantity=0, replace=True).items, [])
            with self.assertRaises(ToolError):
                server.add_to_cart(dish_id="D0001", quantity=0)

    def test_place_order_needs_a_valid_confirmation(self):
        u = make_user("a")
        with as_user(u):
            server.add_to_cart(dish_id="D0001", quantity=1)
            with self.assertRaisesMessage(ToolError, "confirmation"):
                server.place_order(confirmation_id="made-up")
            pv = server.preview_order()
            order = server.place_order(confirmation_id=pv.confirmation_id)
            self.assertEqual(order.status, "PLACED")
            with self.assertRaises(ToolError):
                server.place_order(confirmation_id=pv.confirmation_id)
            self.assertEqual(server.view_cart().items, [])

    def test_users_are_isolated(self):
        a, b = make_user("a"), make_user("b")
        with as_user(a):
            server.add_to_cart(dish_id="D0001", quantity=1)
            pv = server.preview_order()
            order = server.place_order(confirmation_id=pv.confirmation_id)
        with as_user(b):
            with self.assertRaises(ToolError):
                server.track_order(order_id=order.order_id)
            with self.assertRaises(ToolError):
                server.cancel_order(order_id=order.order_id)
            self.assertEqual(server.view_cart().items, [])

    def test_no_token_means_no_access(self):
        with patch("mcpserver.server.get_access_token", return_value=None):
            with self.assertRaises(ToolError):
                server.view_cart()

    def test_track_and_cancel(self):
        u = make_user("a")
        with as_user(u):
            server.add_to_cart(dish_id="D0001", quantity=1)
            order = server.place_order(confirmation_id=server.preview_order().confirmation_id)
            self.assertEqual(server.track_order(order_id=order.order_id).status, "PLACED")
            self.assertEqual(server.cancel_order(order_id=order.order_id).status, "CANCELLED")