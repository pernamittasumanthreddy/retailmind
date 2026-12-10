"""Supplier URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import PurchaseOrderViewSet, SupplierPerformanceView, SupplierProductViewSet, SupplierViewSet

router = DefaultRouter()
router.register("purchase-orders", PurchaseOrderViewSet, basename="purchase-order")
router.register("mappings", SupplierProductViewSet, basename="supplier-product")
router.register("", SupplierViewSet, basename="supplier")

urlpatterns = [
    path("performance/", SupplierPerformanceView.as_view(), name="supplier-performance"),
    path("", include(router.urls)),
]
