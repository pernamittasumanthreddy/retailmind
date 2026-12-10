"""Notifications URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import NotificationViewSet, ScanAlertsView

router = DefaultRouter()
router.register("", NotificationViewSet, basename="notification")

urlpatterns = [
    path("scan/", ScanAlertsView.as_view(), name="notification-scan"),
    path("", include(router.urls)),
]
