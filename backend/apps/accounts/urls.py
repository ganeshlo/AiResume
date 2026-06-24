from django.urls import path

from apps.accounts.views import (
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    RegisterView,
    VerifyEmailView,
)

app_name = "accounts"

urlpatterns = [
    path("register/",      RegisterView.as_view(),    name="register"),
    path("login/",         LoginView.as_view(),       name="login"),
    path("token/refresh/", RefreshView.as_view(),     name="token_refresh"),
    path("logout/",        LogoutView.as_view(),      name="logout"),
    path("verify-email/",  VerifyEmailView.as_view(), name="verify_email"),
    path("me/",            MeView.as_view(),          name="me"),
]
