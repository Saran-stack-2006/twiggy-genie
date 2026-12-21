from django.db import models

# Create your models here.
import hashlib
import secrets
from datetime import timedelta
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

DIETS = ("veg", "jain", "eggetarian", "nonveg")

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    address = models.CharField(max_length=300, blank=True)
    city = models.CharField(max_length=60)
    diet = models.CharField(max_length=12, choices=[(d, d) for d in DIETS])
    allergens = models.JSONField(default=list, blank=True)
    budget = models.PositiveIntegerField(default=500)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)

def _hash(raw):
    return hashlib.sha256(raw.encode()).hexdigest()

class ApiToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()

    @classmethod
    def issue(cls, user, days=45):
        raw = secrets.token_urlsafe(32)
        cls.objects.create(user=user, digest=_hash(raw),
                           expires_at=timezone.now() + timedelta(days=days))
        return raw

    @classmethod
    def lookup(cls, raw):
        return cls.objects.filter(digest=_hash(raw), expires_at__gt=timezone.now()).first()