import secrets
from django.contrib.auth.models import User
from django.db import models


class Restaurant(models.Model):
    id = models.CharField(primary_key=True, max_length=10)
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=60, db_index=True)
    cuisine = models.CharField(max_length=60)
    description = models.TextField(blank=True)  # untrusted: never send to the AI
    lat = models.FloatField()
    lng = models.FloatField()
    rating = models.FloatField()
    open_hours = models.CharField(max_length=20)
    is_open = models.BooleanField()
    price_band = models.PositiveSmallIntegerField()


class Dish(models.Model):
    id = models.CharField(primary_key=True, max_length=10)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="dishes")
    name = models.CharField(max_length=200)
    veg_type = models.CharField(max_length=10)  # veg, egg, nonveg
    jain_friendly = models.BooleanField()
    spice_level = models.PositiveSmallIntegerField()
    allergens = models.JSONField(default=list)
    price = models.PositiveIntegerField()
    prep_minutes = models.PositiveIntegerField()
    rating = models.FloatField()


class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField()

    class Meta:
        unique_together = ("user", "dish")


class Confirmation(models.Model):
    id = models.CharField(primary_key=True, max_length=64, default=secrets.token_hex)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    snapshot = models.JSONField()
    total = models.PositiveIntegerField()
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    large_asked = models.BooleanField(default=False)


class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    items = models.JSONField()
    total = models.PositiveIntegerField()
    eta_minutes = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled = models.BooleanField(default=False)