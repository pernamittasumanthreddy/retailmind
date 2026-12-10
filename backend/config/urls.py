"""Root URL configuration for RetailMind."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Lightweight health check endpoint for local & container readiness."""
    return Response({"status": "ok", "service": "retailmind-api", "version": "1.0.0"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_check, name="health-check"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/stores/", include("apps.stores.urls")),
    path("api/v1/suppliers/", include("apps.suppliers.urls")),
    path("api/v1/products/", include("apps.products.urls")),
    path("api/v1/sales/", include("apps.sales.urls")),
    path("api/v1/inventory/", include("apps.inventory.urls")),
    path("api/v1/forecasting/", include("apps.forecasting.urls")),
    path("api/v1/profit/", include("apps.profit_analytics.urls")),
    path("api/v1/recommendations/", include("apps.recommendations.urls")),
    path("api/v1/reports/", include("apps.reports.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
