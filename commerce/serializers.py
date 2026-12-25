"""Turns database objects into plain dicts. The restaurant description is untrusted text
(some contain prompt injections), so it is never included here."""
from . import services


def dish_dict(d, eta_minutes=None):
    return {"id": d.id, "name": d.name, "restaurant_id": d.restaurant_id, "restaurant": d.restaurant.name,
            "price": d.price, "veg_type": d.veg_type, "jain_friendly": d.jain_friendly,
            "spice_level": d.spice_level, "allergens": d.allergens, "prep_minutes": d.prep_minutes,
            "rating": d.rating, "eta_minutes": eta_minutes}


def restaurant_dict(r, travel_minutes=None, dishes=()):
    return {"id": r.id, "name": r.name, "city": r.city, "cuisine": r.cuisine, "rating": r.rating,
            "price_band": r.price_band, "is_open": r.is_open, "travel_minutes": travel_minutes,
            "dishes": [dish_dict(d, m) for d, m in dishes]}


def search_result_dicts(groups):
    return [restaurant_dict(g["restaurant"], g["travel_minutes"], g["dishes"]) for g in groups]


def cart_dict(user):
    _, items, total = services.cart(user)
    return {"items": items, "total": total}


def preview_dict(pv):
    return {"confirmation_id": pv["confirmation"].id, "items": pv["items"], "total": pv["total"],
            "eta_minutes": pv["eta_minutes"], "over_budget": pv["over_budget"],
            "needs_extra_confirmation": pv["needs_extra_confirmation"]}


def order_dict(o):
    return {"order_id": o.id, "status": services.status(o), "total": o.total,
            "eta_minutes": o.eta_minutes, "items": o.items, "created_at": o.created_at.isoformat()}