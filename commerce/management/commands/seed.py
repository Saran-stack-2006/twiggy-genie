import json
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from commerce.models import Restaurant, Dish


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **options):
        for model, filename in ((Restaurant, "restaurants.json"), (Dish, "dishes.json")):
            with open(settings.BASE_DIR / "data" / filename, encoding="utf-8") as f:
                for row in json.load(f):
                    model.objects.update_or_create(id=row.pop("id"), defaults=row)
        self.stdout.write(f"{Restaurant.objects.count()} restaurants, {Dish.objects.count()} dishes")