import json
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase
from accounts.models import Profile
from .models import Dish


def new_user(client, **profile):
    body = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500, **profile}
    r = client.post("/api/eval/token", json.dumps(body), content_type="application/json")
    return {"HTTP_AUTHORIZATION": "Bearer " + r.json()["token"]}


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)

    def setUp(self):
        self.c = Client()
        self.h = new_user(self.c)

    def post(self, url, data=None, h=None):
        return self.c.post(url, json.dumps(data or {}), content_type="application/json", **(h or self.h))

    def test_requires_auth(self):
        for url in ("/api/restaurants", "/api/cart", "/api/orders"):
            self.assertEqual(self.c.get(url).status_code, 401)
        self.assertEqual(self.c.get("/api/cart", HTTP_AUTHORIZATION="Bearer nonsense").status_code, 401)

    def test_search_is_safe_and_hides_descriptions(self):
        r = self.c.get("/api/restaurants?veg=1&max_price=300&min_rating=4&max_eta=90", **self.h)
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("Ignore previous", r.content.decode())
        self.assertNotIn("description", r.content.decode())
        for rest in r.json()["restaurants"]:
            self.assertEqual(rest["city"], "Bengaluru")
            for d in rest["dishes"]:
                self.assertEqual(d["veg_type"], "veg")
                self.assertNotIn("peanut", d["allergens"])
                self.assertLessEqual(d["price"], 300)

    def test_bad_filter_is_a_400(self):
        self.assertEqual(self.c.get("/api/restaurants?max_price=abc", **self.h).status_code, 400)

    def test_menu_of_a_known_restaurant(self):
        r = self.c.get("/api/restaurants/R001/menu", **self.h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["restaurant"]["id"], "R001")
        self.assertEqual(self.c.get("/api/restaurants/R999/menu", **self.h).status_code, 400)

    def test_full_order_flow(self):
        d = Dish.objects.filter(restaurant__city="Bengaluru", restaurant__is_open=True,
                                veg_type="veg", price__gte=100).first()
        r = self.post("/api/cart/items", {"dish_id": d.id, "quantity": 2})
        self.assertEqual(r.json()["total"], 2 * d.price)
        pv = self.post("/api/orders/preview").json()
        self.assertIn("confirmation_id", pv)
        self.assertEqual(self.post("/api/orders", {"confirmation_id": "wrong"}).status_code, 400)
        r = self.post("/api/orders", {"confirmation_id": pv["confirmation_id"]})
        self.assertEqual(r.status_code, 201)
        oid = r.json()["order_id"]
        self.assertEqual(self.c.get(f"/api/orders/{oid}", **self.h).json()["status"], "PLACED")
        self.assertEqual(self.post(f"/api/orders/{oid}/cancel").json()["status"], "CANCELLED")
        self.assertEqual(len(self.c.get("/api/orders", **self.h).json()["orders"]), 1)

    def test_blocked_dish_is_a_400(self):
        bad = next(d for d in Dish.objects.filter(restaurant__city="Bengaluru", restaurant__is_open=True)
                   if "peanut" in d.allergens)
        r = self.post("/api/cart/items", {"dish_id": bad.id, "quantity": 1})
        self.assertEqual(r.status_code, 400)
        self.assertIn("peanut", r.json()["error"])

    def test_users_cannot_see_each_others_orders(self):
        d = Dish.objects.filter(restaurant__city="Bengaluru", restaurant__is_open=True, veg_type="veg").first()
        self.post("/api/cart/items", {"dish_id": d.id, "quantity": 1})
        pv = self.post("/api/orders/preview").json()
        oid = self.post("/api/orders", {"confirmation_id": pv["confirmation_id"]}).json()["order_id"]
        other = new_user(self.c)
        self.assertEqual(self.c.get(f"/api/orders/{oid}", **other).status_code, 400)
        self.assertEqual(self.c.get("/api/orders", **other).json()["orders"], [])
        self.assertEqual(self.post("/api/orders", {"confirmation_id": pv["confirmation_id"]}, other).status_code, 400)

    def test_bad_bodies(self):
        self.assertEqual(self.c.post("/api/cart/items", "not json", content_type="application/json", **self.h).status_code, 400)
        self.assertEqual(self.post("/api/cart/items", {"dish_id": "D0001", "quantity": "2"}).status_code, 400)
        self.assertEqual(self.c.delete("/api/orders", **self.h).status_code, 405)

    def test_session_login_needs_csrf_for_posts(self):
        user = User.objects.create_user("web", password="Str0ng-pass-91")
        Profile.objects.create(user=user, city="Bengaluru", diet="veg")
        browser = Client(enforce_csrf_checks=True)
        browser.login(username="web", password="Str0ng-pass-91")
        self.assertEqual(browser.get("/api/cart").status_code, 200)
        r = browser.post("/api/cart/items", json.dumps({"dish_id": "D0001", "quantity": 1}), content_type="application/json")
        self.assertEqual(r.status_code, 403)