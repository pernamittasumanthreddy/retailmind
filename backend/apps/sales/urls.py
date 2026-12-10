"""Sales URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import BusinessOverviewView, SaleViewSet

router = DefaultRouter()
router.register("", SaleViewSet, basename="sale")

urlpatterns = [
    path("overview/", BusinessOverviewView.as_view(), name="business-overview"),
    path("", include(router.urls)),
]
