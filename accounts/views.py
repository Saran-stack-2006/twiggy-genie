from django.shortcuts import render

# Create your views here.
import json
import uuid
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .forms import ProfileForm, SignupForm
from .models import ApiToken, Profile
from .rules import CITY_CENTRES, DIETS, normalize_allergen, normalize_city


def home(request):
    return render(request, "home.html")


def signup(request):
    user_form = SignupForm(request.POST or None)
    profile_form = ProfileForm(request.POST or None)
    if request.method == "POST" and user_form.is_valid() and profile_form.is_valid():
        with transaction.atomic():
            user = user_form.save()
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.save()
        login(request, user)
        return redirect("/")
    return render(request, "signup.html", {"user_form": user_form, "profile_form": profile_form})


@login_required
def profile(request):
    obj, _ = Profile.objects.get_or_create(
        user=request.user, defaults={"city": "Bengaluru", "diet": "veg"})
    form = ProfileForm(request.POST or None, instance=obj)
    saved = False
    if request.method == "POST" and form.is_valid():
        form.save()
        saved = True
    return render(request, "profile.html", {"form": form, "saved": saved})


@csrf_exempt
@require_POST
def eval_token(request):
    try:
        data = json.loads(request.body)
        diet = data["diet"]
        city = normalize_city(data["city"])
        allergens = sorted({normalize_allergen(a) for a in data.get("allergens", [])})
        budget = int(data.get("budget", 500))
        if diet not in DIETS or city is None or budget <= 0:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"error": "invalid profile"}, status=400)
    with transaction.atomic():
        user = User.objects.create_user(f"eval-{uuid.uuid4().hex[:12]}")
        lat, lng = CITY_CENTRES[city]
        Profile.objects.create(user=user, city=city, diet=diet, allergens=allergens,
                               budget=budget, lat=lat, lng=lng)
    return JsonResponse({"token": ApiToken.issue(user)})