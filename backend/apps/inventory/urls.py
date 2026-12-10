"""Inventory URL routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    InventorySummaryView,
    InventoryTransactionViewSet,
    StockAdjustView,
    StockInView,
    StockOutView,
    StockReconciliationView,
)

router = DefaultRouter()
router.register("transactions", InventoryTransactionViewSet, basename="inventory-transaction")

urlpatterns = [
    path("summary/", InventorySummaryView.as_view(), name="inventory-summary"),
    path("stock-in/", StockInView.as_view(), name="inventory-stock-in"),
    path("stock-out/", StockOutView.as_view(), name="inventory-stock-out"),
    path("adjust/", StockAdjustView.as_view(), name="inventory-adjust"),
    path("reconcile/", StockReconciliationView.as_view(), name="inventory-reconcile"),
    path("", include(router.urls)),
]
