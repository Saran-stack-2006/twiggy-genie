import json
from django.contrib.auth.models import User
from django.test import Client, TestCase
from accounts.models import ApiToken


def post_json(c, body):
    return c.post("/api/eval/token", json.dumps(body), content_type="application/json")


class AccountTests(TestCase):
    def test_eval_token_creates_user_with_profile(self):
        r = post_json(Client(), {"diet": "veg", "allergens": ["Peanuts", "tree nut"],
                                 "city": "bengaluru", "budget": 500})
        self.assertEqual(r.status_code, 200)
        token = r.json()["token"]
        profile = ApiToken.lookup(token).user.profile
        self.assertEqual((profile.city, profile.allergens), ("Bengaluru", ["peanut", "tree_nut"]))
        self.assertFalse(ApiToken.objects.filter(digest=token).exists())  # only the hash is stored

    def test_eval_token_rejects_bad_input(self):
        c = Client()
        for bad in [{"diet": "vegan", "allergens": [], "city": "Delhi"},
                    {"diet": "veg", "allergens": [], "city": "Paris"},
                    {"diet": "veg", "allergens": 5, "city": "Delhi"}]:
            self.assertEqual(post_json(c, bad).status_code, 400)
        self.assertEqual(c.get("/api/eval/token").status_code, 405)

    def test_budget_defaults_to_500(self):
        r = post_json(Client(), {"diet": "jain", "allergens": [], "city": "Pune"})
        self.assertEqual(ApiToken.lookup(r.json()["token"]).user.profile.budget, 500)

    def test_signup_profile_logout_login(self):
        c = Client()
        self.assertEqual(c.get("/profile/").status_code, 302)  # needs login
        r = c.post("/signup/", {"username": "asha", "password1": "Str0ng-pass-91",
                                "password2": "Str0ng-pass-91", "address": "MG Road",
                                "city": "Chennai", "diet": "jain", "allergens": ["soy", "egg"],
                                "budget": 400})
        self.assertEqual(r.status_code, 302)
        profile = User.objects.get(username="asha").profile
        self.assertEqual((profile.diet, profile.allergens), ("jain", ["soy", "egg"]))
        r = c.post("/profile/", {"address": "x", "city": "Pune", "diet": "veg",
                                 "allergens": [], "budget": 300})
        self.assertIn("Saved", r.content.decode())
        c.post("/accounts/logout/")
        r = c.post("/accounts/login/", {"username": "asha", "password": "Str0ng-pass-91"})
        self.assertEqual(r.status_code, 302)