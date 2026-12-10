"""Atomic inventory movement services and threshold alert triggers."""

from decimal import Decimal
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.notifications.models import Notification
from apps.products.models import Product
from .models import InventoryTransaction


def evaluate_product_stock_alerts(product: Product) -> None:
    """Create database-driven alerts when stock crosses low/out/overstock thresholds."""
    if product.current_stock <= 0:
        exists = Notification.objects.filter(
            store=product.store,
            related_product=product,
            alert_type=Notification.ALERT_OUT_OF_STOCK,
            is_read=False,
        ).exists()
        if not exists:
            Notification.objects.create(
                store=product.store,
                alert_type=Notification.ALERT_OUT_OF_STOCK,
                severity=Notification.SEVERITY_CRITICAL,
                title=f"Out of stock: {product.name}",
                message=f"SKU {product.sku} has reached 0 units on hand. Immediate replenishment required.",
                related_product=product,
            )
    elif product.current_stock <= product.minimum_stock:
        exists = Notification.objects.filter(
            store=product.store,
            related_product=product,
            alert_type=Notification.ALERT_LOW_INVENTORY,
            is_read=False,
        ).exists()
        if not exists:
            Notification.objects.create(
                store=product.store,
                alert_type=Notification.ALERT_LOW_INVENTORY,
                severity=Notification.SEVERITY_WARNING,
                title=f"Low stock alert: {product.name}",
                message=(
                    f"SKU {product.sku} is at {product.current_stock} units "
                    f"(minimum threshold: {product.minimum_stock})."
                ),
                related_product=product,
            )
    elif product.maximum_stock > 0 and product.current_stock > product.maximum_stock:
        exists = Notification.objects.filter(
            store=product.store,
            related_product=product,
            alert_type=Notification.ALERT_OVERSTOCK,
            is_read=False,
        ).exists()
        if not exists:
            Notification.objects.create(
                store=product.store,
                alert_type=Notification.ALERT_OVERSTOCK,
                severity=Notification.SEVERITY_INFO,
                title=f"Overstock warning: {product.name}",
                message=(
                    f"SKU {product.sku} holds {product.current_stock} units, exceeding "
                    f"maximum target of {product.maximum_stock}."
                ),
                related_product=product,
            )


@transaction.atomic
def apply_stock_movement(
    *,
    product: Product,
    quantity_delta: int,
    transaction_type: str,
    user=None,
    unit_cost: Decimal | None = None,
    reference_type: str = "",
    reference_id: str = "",
    note: str = "",
) -> InventoryTransaction:
    """
    Atomically update product stock and append a permanent InventoryTransaction entry.
    Prevents negative stock outcomes.
    """
    locked_product = Product.objects.select_for_update().get(pk=product.pk)
    stock_before = locked_product.current_stock
    stock_after = stock_before + int(quantity_delta)

    if stock_after < 0:
        raise ValidationError(
            {
                "stock": (
                    f"Insufficient stock for {locked_product.name} ({locked_product.sku}). "
                    f"Available: {stock_before}, requested change: {quantity_delta}."
                )
            }
        )

    locked_product.current_stock = stock_after
    locked_product.save(update_fields=["current_stock", "updated_at"])

    tx = InventoryTransaction.objects.create(
        store=locked_product.store,
        product=locked_product,
        transaction_type=transaction_type,
        quantity_delta=int(quantity_delta),
        stock_before=stock_before,
        stock_after=stock_after,
        unit_cost=unit_cost if unit_cost is not None else locked_product.purchase_price,
        reference_type=reference_type,
        reference_id=str(reference_id),
        note=note,
        created_by=user if (user and getattr(user, "is_authenticated", False)) else None,
    )
    evaluate_product_stock_alerts(locked_product)
    return tx
