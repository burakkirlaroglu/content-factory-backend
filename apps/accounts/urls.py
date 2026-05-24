# apps/accounts/urls.py

from django.urls import path

from apps.accounts.views import (
    CurrentUserAPIView,
    LoginAPIView,
)

urlpatterns = [
    path("login/", LoginAPIView.as_view(), name="auth-login"),
    path("me/", CurrentUserAPIView.as_view(), name="auth-me"),
]