"""Recommendations URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import GenerateRecommendationsView, InventoryRecommendationViewSet, ReorderSimulationView

router = DefaultRouter()
router.register("", InventoryRecommendationViewSet, basename="recommendation")

urlpatterns = [
    path("generate/", GenerateRecommendationsView.as_view(), name="recommendations-generate"),
    path("simulate/", ReorderSimulationView.as_view(), name="recommendations-simulate"),
    path("", include(router.urls)),
]
