from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from .agent import HIDDEN_FROM_MODEL, NO, YES, cart_text, clean_error, compact, preview_text, remember, visible_tools
from .models import Chat

DISH = {"id": "D0001", "name": "Mysore Masala Dosa", "restaurant": "Chaat Hub 1", "restaurant_id": "R001",
        "price": 343, "veg_type": "veg", "spice_level": 2, "eta_minutes": 34, "rating": 4.2, "allergens": []}


class AgentRuleTests(SimpleTestCase):
    def test_yes_only_matches_a_plain_yes(self):
        for ok in ("yes", "Yes!", "YES please", "ok", "confirm", "haan", "go ahead", " y "):
            self.assertTrue(YES.fullmatch(ok.strip()), ok)
        for not_yes in ("yes but make it spicy", "yes and add a drink", "no", "maybe", "yesterday", "ok add one more"):
            self.assertFalse(YES.fullmatch(not_yes), not_yes)

    def test_no_matches_a_plain_no(self):
        for ok in ("no", "No.", "cancel", "nahi", "no thanks"):
            self.assertTrue(NO.fullmatch(ok), ok)
        self.assertFalse(NO.fullmatch("no, make it two"))

    def test_the_model_never_sees_place_order_or_preview_order(self):
        tools = [SimpleNamespace(name=n) for n in
                 ("search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order",
                  "place_order", "track_order", "cancel_order")]
        shown = {t.name for t in visible_tools(tools)}
        self.assertEqual(HIDDEN_FROM_MODEL, {"place_order", "preview_order"})
        self.assertFalse(shown & HIDDEN_FROM_MODEL)
        self.assertEqual(len(shown), 6)

    def test_compact_search_keeps_the_ids_the_model_needs(self):
        out = compact("search_restaurants", {"restaurants": [{"dishes": [DISH]}]})
        self.assertIn("D0001", out)
        self.assertIn("Rs 343", out)
        self.assertEqual(compact("search_restaurants", {"restaurants": []}), "No matching dishes.")

    def test_preview_text_warns_about_budget_and_large_orders(self):
        p = {"items": [{"qty": 20, "name": "Dosa", "price": 343, "restaurant": "Chaat Hub 1"}], "total": 6860,
             "eta_minutes": 49, "over_budget": True, "needs_extra_confirmation": True}
        text = preview_text(p, 500)
        for part in ("20 × Dosa", "₹6860", "budget of ₹500", "second confirmation", "Reply YES"):
            self.assertIn(part, text)

    def test_misc_helpers(self):
        self.assertEqual(clean_error("Error executing tool add_to_cart: Blocked: x contains peanut"), "Blocked: x contains peanut")
        self.assertEqual(cart_text({"items": [], "total": 0}), "empty")


class RememberTests(TestCase):
    def test_remember_keeps_recent_dishes_without_duplicates(self):
        chat = Chat.objects.create(user=User.objects.create_user("u"))
        remember(chat, "search_restaurants", {"restaurants": [{"dishes": [DISH, DISH]}]})
        remember(chat, "view_cart", {})
        self.assertEqual([d["id"] for d in chat.seen], ["D0001"])