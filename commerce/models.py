from django.db import models

# Create your models here.
import secrets
from django.contrib.auth.models import User
from django.db import models

class Restaurant(models.Model):
    ext_id = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=60, db_index=True)
    cuisine = models.CharField(max_length=200)
    rating = models.FloatField(default=0)
    lat = models.FloatField()
    lng = models.FloatField()
    is_open = models.BooleanField(default=True)
    description = models.TextField(blank=True)  # untrusted: never send to the AI

class Dish(models.Model):
    ext_id = models.CharField(max_length=40, unique=True)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="dishes")
    name = models.CharField(max_length=200)
    price = models.PositiveIntegerField()
    is_veg = models.BooleanField()
    is_jain = models.BooleanField(default=False)
    has_egg = models.BooleanField(default=False)
    spice = models.PositiveSmallIntegerField(default=0)
    allergens = models.JSONField(default=list)
    prep_minutes = models.PositiveIntegerField(default=20)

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
