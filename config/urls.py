from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path
from accounts import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", lambda request: HttpResponse("ok")),
    path("", views.home),
    path("signup/", views.signup, name="signup"),
    path("profile/", views.profile, name="profile"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("api/eval/token", views.eval_token),
    path("api/", include("commerce.urls")),
    path("", include("genie.urls")),
]