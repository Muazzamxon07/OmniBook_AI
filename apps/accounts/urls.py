from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.OmniLoginView.as_view(), name="login"),
    path("logout/", views.OmniLogoutView.as_view(), name="logout"),
    path("signup/", views.signup, name="signup"),
    path("profile/", views.profile_view, name="profile"),
]

