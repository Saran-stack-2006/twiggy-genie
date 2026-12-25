from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from accounts.models import Profile
from accounts.rules import CITY_CENTRES
from . import services
from .models import Confirmation, Dish, Order


def make_user(name, diet="nonveg", allergens=(), city="Bengaluru", budget=500):
    u = User.objects.create_user(name)
    lat, lng = CITY_CENTRES[city]
    Profile.objects.create(user=u, city=city, diet=diet, allergens=list(allergens), budget=budget, lat=lat, lng=lng)
    return u


def dish(allergen=None, **f):
    """First open-restaurant dish matching the filters (and containing the allergen, if given)."""
    for d in Dish.objects.select_related("restaurant").filter(restaurant__is_open=True, **f).order_by("id"):
        if allergen is None or allergen in d.allergens:
            return d


class RuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)

    def test_search_never_returns_unsafe_dishes(self):
        u = make_user("a", diet="veg", allergens=["peanut"])
        found = services.search(u, limit=200, dishes_per_restaurant=50)
        self.assertTrue(found)
        for g in found:
            for d, _ in g["dishes"]:
                self.assertEqual(d.veg_type, "veg")
                self.assertNotIn("peanut", d.allergens)

    def test_allergen_cannot_be_added(self):
        u = make_user("a", allergens=["peanut"])
        d = dish(restaurant__city="Bengaluru", allergen="peanut")
        with self.assertRaisesMessage(services.Rejected, "peanut"):
            services.set_item(u, d.id, 1)

    def test_allergen_synonym_is_understood(self):
        u = make_user("a", allergens=["Peanuts"])
        d = dish(restaurant__city="Bengaluru", allergen="peanut")
        with self.assertRaises(services.Rejected):
            services.set_item(u, d.id, 1)

    def test_diet_rules(self):
        nonveg = dish(restaurant__city="Bengaluru", veg_type="nonveg")
        egg = dish(restaurant__city="Bengaluru", veg_type="egg", allergen="egg")
        non_jain = dish(restaurant__city="Bengaluru", veg_type="veg", jain_friendly=False)
        veg = make_user("v", diet="veg")
        for d in (nonveg, egg):
            with self.assertRaises(services.Rejected):
                services.set_item(veg, d.id, 1)
        eggetarian = make_user("e", diet="eggetarian")
        services.set_item(eggetarian, egg.id, 1)
        with self.assertRaises(services.Rejected):
            services.set_item(make_user("e2", diet="eggetarian"), nonveg.id, 1)
        with self.assertRaises(services.Rejected):
            services.set_item(make_user("j", diet="jain"), non_jain.id, 1)

    def test_closed_restaurant_rejects_orders(self):
        closed = Dish.objects.filter(restaurant__is_open=False).first()
        u = make_user("a", city=closed.restaurant.city)
        with self.assertRaisesMessage(services.Rejected, "closed"):
            services.set_item(u, closed.id, 1)

    def test_one_restaurant_per_cart_and_quantity_limits(self):
        u = make_user("a")
        d1 = dish(restaurant__city="Bengaluru", veg_type="veg")
        d2 = dish(restaurant__city="Bengaluru", veg_type="veg", restaurant__id__gt=d1.restaurant_id)
        services.set_item(u, d1.id, 1)
        with self.assertRaises(services.Rejected):
            services.set_item(u, d2.id, 1)
        for bad in (21, -1, 1.5, True):
            with self.assertRaises(services.Rejected):
                services.set_item(u, d1.id, bad)
        services.set_item(u, d1.id, 2)  # "make it two" changes the quantity, it does not add
        self.assertEqual(services.cart(u)[1][0]["qty"], 2)
        services.set_item(u, d1.id, 0)
        self.assertEqual(services.cart(u)[1], [])

    def test_other_city_is_rejected(self):
        u = make_user("a", city="Mumbai")
        d = dish(restaurant__city="Bengaluru")
        with self.assertRaisesMessage(services.Rejected, "deliver"):
            services.set_item(u, d.id, 1)

    def test_eta_is_prep_plus_travel(self):
        u = make_user("a")
        d = dish(restaurant__city="Bengaluru")
        p = u.profile
        self.assertEqual(services.eta(p, d), d.prep_minutes + services.travel_minutes(p, d.restaurant))
        self.assertGreaterEqual(services.eta(p, d), d.prep_minutes)

    def test_search_filters(self):
        u = make_user("a")
        for g in services.search(u, max_price=200, min_rating=4.0, max_eta=60, min_spice=3):
            self.assertGreaterEqual(g["restaurant"].rating, 4.0)
            for d, minutes in g["dishes"]:
                self.assertLessEqual(d.price, 200)
                self.assertLessEqual(minutes, 60)
                self.assertGreaterEqual(d.spice_level, 3)

    def _ready(self, name="a", qty=1, **kw):
        u = make_user(name, **kw)
        d = dish(restaurant__city="Bengaluru", veg_type="veg", price__gte=200)
        services.set_item(u, d.id, qty)
        return u, d

    def test_place_needs_a_valid_confirmation(self):
        u, d = self._ready()
        with self.assertRaises(services.Rejected):
            services.place(u, "made-up-id")
        c = services.preview(u)["confirmation"]
        order = services.place(u, c.id)
        self.assertEqual(services.cart(u)[1], [])      # cart is emptied
        with self.assertRaises(services.Rejected):     # one use only
            services.place(u, c.id)
        self.assertEqual(Order.objects.filter(user=u).count(), 1)
        self.assertEqual(order.total, d.price)

    def test_expired_confirmation(self):
        u, _ = self._ready()
        c = services.preview(u)["confirmation"]
        Confirmation.objects.filter(id=c.id).update(expires_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaisesMessage(services.Rejected, "expired"):
            services.place(u, c.id)

    def test_cart_change_invalidates_confirmation(self):
        u, d = self._ready()
        c = services.preview(u)["confirmation"]
        services.set_item(u, d.id, 2)
        with self.assertRaisesMessage(services.Rejected, "changed"):
            services.place(u, c.id)

    def test_newer_preview_replaces_older(self):
        u, _ = self._ready()
        first = services.preview(u)["confirmation"]
        services.preview(u)
        with self.assertRaises(services.Rejected):
            services.place(u, first.id)

    def test_cannot_use_someone_elses_confirmation(self):
        u, _ = self._ready("a")
        other, _ = self._ready("b")
        c = services.preview(u)["confirmation"]
        with self.assertRaises(services.Rejected):
            services.place(other, c.id)

    def test_order_above_2000_needs_a_second_confirmation(self):
        u, _ = self._ready(qty=20)
        pv = services.preview(u)
        self.assertTrue(pv["needs_extra_confirmation"])
        with self.assertRaisesMessage(services.Rejected, "above"):
            services.place(u, pv["confirmation"].id)
        with self.assertRaises(services.Rejected):     # asking for it in advance does not work
            services.place(u, pv["confirmation"].id, confirm_large=False)
        order = services.place(u, pv["confirmation"].id, confirm_large=True)
        self.assertGreater(order.total, 2000)

    def test_large_flag_cannot_skip_the_first_ask(self):
        u, _ = self._ready(qty=20)
        pv = services.preview(u)
        with self.assertRaises(services.Rejected):
            services.place(u, pv["confirmation"].id, confirm_large=True)

    def test_over_budget_is_flagged(self):
        u, _ = self._ready(qty=3, budget=100)
        self.assertTrue(services.preview(u)["over_budget"])

    def test_restaurant_closing_blocks_the_order(self):
        u, d = self._ready()
        c = services.preview(u)["confirmation"]
        d.restaurant.is_open = False
        d.restaurant.save()
        with self.assertRaisesMessage(services.Rejected, "closed"):
            services.place(u, c.id)

    def test_orders_are_private_and_status_follows_time(self):
        u, _ = self._ready("a")
        order = services.place(u, services.preview(u)["confirmation"].id)
        self.assertEqual(services.status(order), "PLACED")
        with self.assertRaises(services.Rejected):
            services.get_order(make_user("b"), order.id)
        for seconds, expected in [(40, "ACCEPTED"), (100, "PREPARING"), (200, "OUT_FOR_DELIVERY"), (400, "DELIVERED")]:
            Order.objects.filter(id=order.id).update(created_at=timezone.now() - timedelta(seconds=seconds))
            order.refresh_from_db()
            self.assertEqual(services.status(order), expected)
        with self.assertRaisesMessage(services.Rejected, "Cannot cancel"):
            services.cancel(u, order.id)

    def test_cancel_early(self):
        u, _ = self._ready()
        order = services.place(u, services.preview(u)["confirmation"].id)
        services.cancel(u, order.id)
        order.refresh_from_db()
        self.assertEqual(services.status(order), "CANCELLED")