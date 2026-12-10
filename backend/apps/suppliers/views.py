"""Supplier and purchase order API views."""

from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission, StoreScopedMixin
from apps.audit.services import record_audit_log
from apps.inventory.services import apply_stock_movement
from apps.stores.services import resolve_store_for_request
from .models import PurchaseOrder, Supplier, SupplierProduct
from .serializers import PurchaseOrderSerializer, SupplierProductSerializer, SupplierSerializer


class SupplierViewSet(StoreScopedMixin, viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "inventory_manager"]
    search_fields = ["name", "code", "contact_person", "email"]
    filterset_fields = ["is_active", "store"]

    def get_queryset(self):
        base = Supplier.objects.select_related("store").annotate(
            product_count=Count("products", distinct=True),
            po_count=Count("purchase_orders", distinct=True),
        )
        return self.get_store_queryset(base).order_by("name")

    def perform_create(self, serializer):
        store = serializer.validated_data.get("store") or resolve_store_for_request(self.request)
        supplier = serializer.save(store=store)
        record_audit_log(
            actor=self.request.user,
            store=store,
            action="SUPPLIER_CREATED",
            resource_type="Supplier",
            resource_id=supplier.id,
            summary=f"Created supplier {supplier.name}",
            request=self.request,
        )


class SupplierProductViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierProductSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "inventory_manager"]
    filterset_fields = ["supplier", "product", "is_preferred"]

    def get_queryset(self):
        store = resolve_store_for_request(self.request, required=False)
        qs = SupplierProduct.objects.select_related("supplier", "product")
        if store:
            qs = qs.filter(supplier__store=store)
        return qs


class PurchaseOrderViewSet(StoreScopedMixin, viewsets.ModelViewSet):
    serializer_class = PurchaseOrderSerializer
    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]
    write_roles = ["super_admin", "store_owner", "inventory_manager"]
    search_fields = ["po_number", "supplier__name"]
    filterset_fields = ["status", "supplier", "store"]

    def get_queryset(self):
        base = PurchaseOrder.objects.select_related("store", "supplier").prefetch_related("items__product")
        return self.get_store_queryset(base).order_by("-order_date", "-id")

    def perform_create(self, serializer):
        store = serializer.validated_data.get("store") or resolve_store_for_request(self.request)
        po = serializer.save(store=store, created_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            store=store,
            action="PURCHASE_ORDER_CREATED",
            resource_type="PurchaseOrder",
            resource_id=po.id,
            summary=f"Created PO {po.po_number} for {po.supplier.name} (${po.total_cost})",
            request=self.request,
        )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def receive(self, request, pk=None):
        """Receive items on a purchase order and update product inventory atomically."""
        po = self.get_object()
        if po.status in (PurchaseOrder.STATUS_RECEIVED, PurchaseOrder.STATUS_CANCELLED):
            return Response(
                {"detail": f"Purchase order is already {po.status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        item_quantities = request.data.get("items")  # optional list of {item_id, quantity}
        all_received = True
        for item in po.items.select_related("product").all():
            remaining = item.quantity_ordered - item.quantity_received
            if remaining <= 0:
                continue
            qty_to_receive = remaining
            if isinstance(item_quantities, list):
                matched = next((x for x in item_quantities if x.get("item_id") == item.id), None)
                if matched is not None:
                    qty_to_receive = min(remaining, max(0, int(matched.get("quantity", 0))))
            if qty_to_receive > 0:
                item.quantity_received += qty_to_receive
                item.save(update_fields=["quantity_received"])
                apply_stock_movement(
                    product=item.product,
                    quantity_delta=qty_to_receive,
                    transaction_type="purchase_receipt",
                    user=request.user,
                    unit_cost=item.unit_cost,
                    reference_type="PurchaseOrder",
                    reference_id=po.po_number,
                    note=f"Received {qty_to_receive} units from {po.po_number}",
                )
            if item.quantity_received < item.quantity_ordered:
                all_received = False

        po.status = PurchaseOrder.STATUS_RECEIVED if all_received else PurchaseOrder.STATUS_PARTIAL
        if all_received:
            po.received_date = timezone.now().date()
        po.save(update_fields=["status", "received_date", "updated_at"])

        record_audit_log(
            actor=request.user,
            store=po.store,
            action="PURCHASE_ORDER_RECEIVED",
            resource_type="PurchaseOrder",
            resource_id=po.id,
            summary=f"Marked PO {po.po_number} as {po.status}",
            request=request,
        )
        return Response(PurchaseOrderSerializer(po).data)


class SupplierPerformanceView(APIView):
    """Evaluate local supplier lead times, fulfillment rates, and spend."""

    permission_classes = [RolePermission]
    allowed_roles = ["super_admin", "store_owner", "inventory_manager", "sales_analyst"]

    def get(self, request):
        store = resolve_store_for_request(request, required=False)
        qs = Supplier.objects.all()
        if store:
            qs = qs.filter(store=store)

        results = []
        for sup in qs:
            pos = PurchaseOrder.objects.filter(supplier=sup)
            total_pos = pos.count()
            received_pos = pos.filter(status=PurchaseOrder.STATUS_RECEIVED)
            total_spend = pos.exclude(status=PurchaseOrder.STATUS_CANCELLED).aggregate(s=Sum("total_cost"))["s"] or 0
            on_time = 0
            lead_times = []
            for po in received_pos:
                if po.received_date and po.order_date:
                    lead_times.append((po.received_date - po.order_date).days)
                if po.expected_delivery_date and po.received_date and po.received_date <= po.expected_delivery_date:
                    on_time += 1
            avg_actual_lead = round(sum(lead_times) / len(lead_times), 1) if lead_times else sup.default_lead_time_days
            received_count = received_pos.count()
            on_time_rate = round((on_time / received_count) * 100, 1) if received_count > 0 else 100.0
            results.append(
                {
                    "supplier_id": sup.id,
                    "code": sup.code,
                    "name": sup.name,
                    "rating": float(sup.rating),
                    "default_lead_time_days": sup.default_lead_time_days,
                    "avg_actual_lead_time_days": avg_actual_lead,
                    "total_orders": total_pos,
                    "received_orders": received_count,
                    "on_time_rate_percent": on_time_rate,
                    "total_spend": round(float(total_spend), 2),
                    "supplied_products": sup.products.count(),
                }
            )
        return Response({"suppliers": results})
