# apps/settings/urls.py

from django.urls import path

from apps.settings.views import (
    AppSettingDetailAPIView,
    AppSettingListAPIView,
)

urlpatterns = [
    path(
        "app-settings/",
        AppSettingListAPIView.as_view(),
        name="app-setting-list",
    ),
    path(
        "app-settings/<str:key>/",
        AppSettingDetailAPIView.as_view(),
        name="app-setting-detail",
    ),
]