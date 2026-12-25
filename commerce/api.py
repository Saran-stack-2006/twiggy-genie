"""Commerce REST API. Clients send "Authorization: Bearer <token>" or use a logged-in session."""
import json
from functools import wraps

from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware
from django.views.decorators.csrf import csrf_exempt

from accounts.models import ApiToken, Profile
from . import services
from .models import Order
from .serializers import cart_dict, dish_dict, order_dict, preview_dict, restaurant_dict, search_result_dicts


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _csrf_ok(request):
    return CsrfViewMiddleware(lambda r: None).process_view(request, None, (), {}) is None


def api(*methods):
    """Checks the HTTP method and the user, and turns rule failures into 400 errors."""
    def decorator(view):
        @csrf_exempt
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                return error("method not allowed", 405)
            header = request.headers.get("Authorization", "")
            if header.lower().startswith("bearer "):
                token = ApiToken.lookup(header[7:].strip())
                user = token.user if token else None
            else:
                user = request.user if request.user.is_authenticated else None
                if user and request.method != "GET" and not _csrf_ok(request):
                    return error("CSRF check failed", 403)
            if user is None or not Profile.objects.filter(user=user).exists():
                return error("authentication required", 401)
            try:
                return view(request, user, *args, **kwargs)
            except services.Rejected as e:
                return error(str(e))
        return wrapper
    return decorator


def body(request):
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        raise services.Rejected("Body must be valid JSON")
    if not isinstance(data, dict):
        raise services.Rejected("Body must be a JSON object")
    return data


def number(request, name, cast, default=None):
    raw = request.GET.get(name)
    if raw in (None, ""):
        return default
    try:
        return cast(raw)
    except ValueError:
        raise services.Rejected(f"{name} must be a number")


@api("GET")
def restaurants(request, user):
    groups = services.search(
        user, query=request.GET.get("q", ""), cuisine=request.GET.get("cuisine", ""),
        restaurant=request.GET.get("name", ""), max_price=number(request, "max_price", int),
        min_rating=number(request, "min_rating", float, 0), max_eta=number(request, "max_eta", int),
        veg_only=request.GET.get("veg") in ("1", "true"), min_spice=number(request, "min_spice", int, 0))
    return JsonResponse({"restaurants": search_result_dicts(groups)})


@api("GET")
def menu(request, user, restaurant_id):
    rows, r = services.menu(user, restaurant_id)
    return JsonResponse({"restaurant": restaurant_dict(r), "dishes": [dish_dict(d, m) for d, m in rows]})


@api("GET", "DELETE")
def cart(request, user):
    if request.method == "DELETE":
        services.clear_cart(user)
    return JsonResponse(cart_dict(user))


@api("POST")
def cart_items(request, user):
    data = body(request)
    services.add_item(user, str(data.get("dish_id", "")), data.get("quantity"), data.get("replace") is True)
    return JsonResponse(cart_dict(user))


@api("POST")
def preview(request, user):
    return JsonResponse(preview_dict(services.preview(user)))


@api("GET", "POST")
def orders(request, user):
    if request.method == "GET":
        return JsonResponse({"orders": [order_dict(o) for o in Order.objects.filter(user=user).order_by("-id")]})
    data = body(request)
    order = services.place(user, str(data.get("confirmation_id", "")), data.get("confirm_large_order") is True)
    return JsonResponse(order_dict(order), status=201)


@api("GET")
def order_detail(request, user, order_id):
    return JsonResponse(order_dict(services.get_order(user, order_id)))


@api("POST")
def order_cancel(request, user, order_id):
    return JsonResponse(order_dict(services.cancel(user, order_id)))