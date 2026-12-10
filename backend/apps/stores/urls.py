"""Store URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import MultiStoreComparisonView, StoreViewSet, SystemSettingViewSet

router = DefaultRouter()
router.register("settings", SystemSettingViewSet, basename="system-setting")
router.register("", StoreViewSet, basename="store")

urlpatterns = [
    path("compare/", MultiStoreComparisonView.as_view(), name="store-compare"),
    path("", include(router.urls)),
]
