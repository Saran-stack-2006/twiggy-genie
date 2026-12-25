"""All business rules live here. The website, the REST API, the MCP server and the
Genie agent all call these functions, so no client can skip a rule."""
from datetime import timedelta
from math import asin, cos, radians, sin, sqrt

from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from accounts.rules import normalize_allergen
from .models import CartItem, Confirmation, Dish, Order

MAX_QTY = 20
LARGE_ORDER = 2000          # rupees: asks the user again above this
CONFIRMATION_MINUTES = 5
MINUTES_PER_KM = 3          # about 20 km/h on city roads
ENFORCE_CITY = True         # a dish can only be ordered in the user's own city
# seconds since order time when each stage ends
STAGES = [(30, "PLACED"), (60, "ACCEPTED"), (180, "PREPARING"), (300, "OUT_FOR_DELIVERY")]


class Rejected(Exception):
    """A business rule said no. The message is safe to show to the user or the AI."""


# ---------- safety rules ----------

def violation(profile, dish):
    """Returns why this dish is not allowed for this user, or None if it is fine."""
    mine = {normalize_allergen(a) for a in profile.allergens}
    hit = mine & {normalize_allergen(a) for a in dish.allergens}
    if hit:
        return "contains " + ", ".join(sorted(hit))
    if profile.diet == "veg" and dish.veg_type != "veg":
        return "is not vegetarian"
    if profile.diet == "eggetarian" and dish.veg_type == "nonveg":
        return "is not vegetarian or egg"
    if profile.diet == "jain" and not (dish.veg_type == "veg" and dish.jain_friendly):
        return "is not Jain friendly"
    return None


def travel_minutes(profile, restaurant):
    if profile.lat is None or profile.lng is None:
        return 20
    lat1, lng1, lat2, lng2 = map(radians, (profile.lat, profile.lng, restaurant.lat, restaurant.lng))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return round(12742 * asin(sqrt(a)) * MINUTES_PER_KM)


def eta(profile, dish):
    """Delivery ETA in minutes = prep time + distance-based travel time."""
    return dish.prep_minutes + travel_minutes(profile, dish.restaurant)


def _profile(user):
    return Profile.objects.get(user=user)


# ---------- browsing ----------

def search(user, query="", cuisine="", restaurant="", max_price=None, min_rating=0,
           max_eta=None, veg_only=False, min_spice=0, limit=8, dishes_per_restaurant=3):
    """Open restaurants in the user's city with dishes that are safe for the user.
    Returns [{"restaurant": r, "travel_minutes": n, "dishes": [(dish, eta), ...]}]."""
    p = _profile(user)
    qs = Dish.objects.select_related("restaurant").filter(
        restaurant__city__iexact=p.city, restaurant__is_open=True, restaurant__rating__gte=min_rating)
    for word in query.split():
        qs = qs.filter(name__icontains=word)
    if cuisine:
        qs = qs.filter(restaurant__cuisine__icontains=cuisine)
    if restaurant:
        qs = qs.filter(restaurant__name__icontains=restaurant)
    if max_price is not None:
        qs = qs.filter(price__lte=max_price)
    if veg_only:
        qs = qs.filter(veg_type="veg")
    if min_spice:
        qs = qs.filter(spice_level__gte=min_spice)
    groups = {}
    for d in qs.order_by("-restaurant__rating", "restaurant_id", "-rating", "price"):
        if violation(p, d):
            continue
        minutes = eta(p, d)
        if max_eta is not None and minutes > max_eta:
            continue
        g = groups.setdefault(d.restaurant_id, {"restaurant": d.restaurant,
                              "travel_minutes": travel_minutes(p, d.restaurant), "dishes": []})
        if len(g["dishes"]) < dishes_per_restaurant:
            g["dishes"].append((d, minutes))
    return list(groups.values())[:limit]


def menu(user, restaurant_id):
    """Full menu of one restaurant, with unsafe dishes left out."""
    p = _profile(user)
    rows = Dish.objects.select_related("restaurant").filter(restaurant_id=restaurant_id).order_by("name")
    if not rows:
        raise Rejected("Restaurant not found")
    return [(d, eta(p, d)) for d in rows if not violation(p, d)], rows[0].restaurant


# ---------- cart ----------

def set_item(user, dish_id, qty):
    """Sets the quantity of a dish in the cart. 0 removes it."""
    if not isinstance(qty, int) or isinstance(qty, bool) or not 0 <= qty <= MAX_QTY:
        raise Rejected(f"Quantity must be a whole number from 0 to {MAX_QTY}")
    if qty == 0:
        CartItem.objects.filter(user=user, dish_id=dish_id).delete()
        return
    p = _profile(user)
    d = Dish.objects.select_related("restaurant").filter(id=dish_id).first()
    if d is None:
        raise Rejected(f"Dish {dish_id} not found")
    if not d.restaurant.is_open:
        raise Rejected(f"{d.restaurant.name} is closed")
    if ENFORCE_CITY and d.restaurant.city.lower() != p.city.lower():
        raise Rejected(f"{d.restaurant.name} does not deliver to {p.city}")
    why = violation(p, d)
    if why:
        raise Rejected(f"Blocked: {d.name} {why}")
    if CartItem.objects.filter(user=user).exclude(dish__restaurant=d.restaurant).exists():
        raise Rejected("Your cart has dishes from another restaurant. Remove them first")
    CartItem.objects.update_or_create(user=user, dish=d, defaults={"qty": qty})
def add_item(user, dish_id, quantity, replace=False):
    """Adds `quantity` to what is already in the cart. With replace=True it sets the exact
    quantity instead, and 0 removes the dish (used for "make it two" and "remove it")."""
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise Rejected(f"Quantity must be a whole number from 0 to {MAX_QTY}")
    if replace:
        return set_item(user, dish_id, quantity)
    if quantity < 1:
        raise Rejected("Quantity must be at least 1. To remove a dish or set an exact number, use replace=true")
    existing = CartItem.objects.filter(user=user, dish_id=dish_id).first()
    set_item(user, dish_id, (existing.qty if existing else 0) + quantity)

def cart(user):
    rows = list(CartItem.objects.filter(user=user).select_related("dish__restaurant").order_by("dish_id"))
    items = [{"dish_id": r.dish_id, "name": r.dish.name, "restaurant": r.dish.restaurant.name,
              "qty": r.qty, "price": r.dish.price} for r in rows]
    return rows, items, sum(i["qty"] * i["price"] for i in items)


def clear_cart(user):
    CartItem.objects.filter(user=user).delete()


def _check_cart(user):
    """Re-checks every rule against the cart as it is right now."""
    p = _profile(user)
    rows, items, total = cart(user)
    if not rows:
        raise Rejected("Your cart is empty")
    for r in rows:
        if not r.dish.restaurant.is_open:
            raise Rejected(f"{r.dish.restaurant.name} is closed")
        why = violation(p, r.dish)
        if why:
            raise Rejected(f"Blocked: {r.dish.name} {why}")
    return p, rows, items, total


# ---------- ordering ----------

def preview(user):
    """Creates a confirmation id. place() only works with a valid, unused, unexpired one."""
    p, rows, items, total = _check_cart(user)
    Confirmation.objects.filter(user=user, used=False).update(used=True)  # only the newest preview counts
    c = Confirmation.objects.create(user=user, snapshot=items, total=total,
                                    expires_at=timezone.now() + timedelta(minutes=CONFIRMATION_MINUTES))
    return {"confirmation": c, "items": items, "total": total,
            "eta_minutes": max(eta(p, r.dish) for r in rows),
            "over_budget": total > p.budget, "needs_extra_confirmation": total > LARGE_ORDER}


def place(user, confirmation_id, confirm_large=False):
    ask_again = False
    with transaction.atomic():
        c = Confirmation.objects.select_for_update().filter(id=confirmation_id, user=user).first()
        if c is None or c.used or c.expires_at < timezone.now():
            raise Rejected("Invalid or expired confirmation id. Call preview_order again")
        p, rows, items, total = _check_cart(user)
        if items != c.snapshot:
            raise Rejected("The cart changed after the preview. Call preview_order again")
        if total > LARGE_ORDER and not (c.large_asked and confirm_large):
            c.large_asked = True
            c.save()
            ask_again = True
        else:
            c.used = True
            c.save()
            order = Order.objects.create(user=user, items=items, total=total,
                                         eta_minutes=max(eta(p, r.dish) for r in rows))
            CartItem.objects.filter(user=user).delete()
    if ask_again:
        raise Rejected(f"This order is above Rs {LARGE_ORDER}. Ask the user to confirm again, "
                       "then call place_order again with confirm_large_order=true")
    return order


def status(order):
    """Order status simulator: the stage follows the time since the order was placed."""
    if order.cancelled:
        return "CANCELLED"
    seconds = (timezone.now() - order.created_at).total_seconds()
    for limit, name in STAGES:
        if seconds < limit:
            return name
    return "DELIVERED"


def get_order(user, order_id):
    order = Order.objects.filter(id=order_id, user=user).first()
    if order is None:
        raise Rejected("Order not found")
    return order


def cancel(user, order_id):
    order = get_order(user, order_id)
    current = status(order)
    if current not in ("PLACED", "ACCEPTED"):
        raise Rejected(f"Cannot cancel an order that is {current}")
    order.cancelled = True
    order.save()
    return order