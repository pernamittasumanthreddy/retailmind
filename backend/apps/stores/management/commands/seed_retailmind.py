"""Seed RetailMind with realistic multi-store retail data, demo accounts, and trained ML models."""

import uuid
from datetime import timedelta
from decimal import Decimal
import numpy as np
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import Role, User
from apps.accounts.serializers import ensure_default_roles
from apps.forecasting.services import (
    generate_and_import_synthetic_dataset,
    generate_store_forecasts,
    train_store_forecasting_models,
)
from apps.inventory.models import InventoryTransaction
from apps.notifications.views import run_store_alert_scan
from apps.products.models import Category, Product
from apps.recommendations.services import compute_product_recommendations
from apps.sales.models import Sale, SaleItem
from apps.stores.models import Store, SystemSetting
from apps.suppliers.models import PurchaseOrder, PurchaseOrderItem, Supplier, SupplierProduct
from ml_engine.synthetic.generator import SYNTHETIC_CATALOG, generate_synthetic_retail_sales


class Command(BaseCommand):
    help = "Seed RetailMind database with roles, demo users, stores, suppliers, products, sales, synthetic ML dataset, and trained models."

    def add_arguments(self, parser):
        parser.add_argument("--skip-ml", action="store_true", help="Skip running local ML training during seeding.")

    def handle(self, *args, **options):
        self.stdout.write("Seeding RetailMind roles, stores, and demo users...")
        roles = ensure_default_roles()

        main_store, _ = Store.objects.get_or_create(
            code="RM-MAIN",
            defaults={
                "name": "Verdant Market — Downtown Flagship",
                "address": "418 Mercer Street",
                "city": "Portland",
                "state": "OR",
                "country": "United States",
                "phone": "(503) 555-0142",
                "email": "downtown@verdantmarket.local",
                "currency_code": "USD",
                "currency_symbol": "$",
                "tax_rate_percent": Decimal("0.00"),
            },
        )
        west_store, _ = Store.objects.get_or_create(
            code="RM-WEST",
            defaults={
                "name": "Verdant Market — Westside Commons",
                "address": "1290 Oakridge Blvd",
                "city": "Portland",
                "state": "OR",
                "country": "United States",
                "phone": "(503) 555-0188",
                "email": "westside@verdantmarket.local",
                "currency_code": "USD",
                "currency_symbol": "$",
                "tax_rate_percent": Decimal("0.00"),
            },
        )

        demo_users = [
            ("admin@retailmind.local", "superadmin", "RetailAdmin#2026", "Elena", "Vance", Role.SUPER_ADMIN, "Platform Administrator"),
            ("owner@retailmind.local", "storeowner", "RetailOwner#2026", "Marcus", "Sterling", Role.STORE_OWNER, "Managing Director"),
            ("inventory@retailmind.local", "invmanager", "RetailInv#2026", "Priya", "Nair", Role.INVENTORY_MANAGER, "Head of Inventory"),
            ("analyst@retailmind.local", "salesanalyst", "RetailAnalyst#2026", "Daniel", "Kowalski", Role.SALES_ANALYST, "Retail Demand Analyst"),
        ]

        owner_user = None
        for email, username, password, first, last, role_code, title in demo_users:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": username,
                    "first_name": first,
                    "last_name": last,
                    "role": roles[role_code],
                    "job_title": title,
                    "active_store": main_store,
                    "is_superuser": role_code == Role.SUPER_ADMIN,
                    "is_staff": role_code == Role.SUPER_ADMIN,
                    "account_status": User.STATUS_ACTIVE,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            user.assigned_stores.add(main_store, west_store)
            if role_code == Role.STORE_OWNER:
                owner_user = user

        SystemSetting.objects.get_or_create(
            key="forecasting_defaults",
            defaults={
                "value": {"default_horizon_days": 30, "safety_factor": 0.5, "low_margin_threshold_pct": 20},
                "description": "Default demand forecasting and reorder recommendation parameters.",
            },
        )

        # Export demo CSV to datasets/ folder
        from pathlib import Path
        datasets_dir = Path(__file__).resolve().parents[5] / "datasets"
        datasets_dir.mkdir(parents=True, exist_ok=True)
        demo_csv_path = datasets_dir / "demo_retail_sales.csv"
        if not demo_csv_path.exists():
            df_csv = generate_synthetic_retail_sales(days=120, store_code=main_store.code, seed=42)
            df_csv.to_csv(demo_csv_path, index=False)
            self.stdout.write(f"Wrote demo dataset CSV to {demo_csv_path}")

        self._seed_store(main_store, owner_user, stock_multiplier=1.0, seed=42, skip_ml=options["skip_ml"])
        self._seed_store(west_store, owner_user, stock_multiplier=0.78, seed=99, skip_ml=True)

        self.stdout.write(self.style.SUCCESS("RetailMind database seeded successfully."))

    def _seed_store(self, store: Store, actor, stock_multiplier: float, seed: int, skip_ml: bool):
        if Product.objects.filter(store=store).exists():
            self.stdout.write(f"Store {store.code} already has products; skipping duplicate seed.")
            return

        suppliers_spec = [
            ("SUP-HERITAGE", "Heritage Artisan Foods", "Clara Moretti", "orders@heritagefoods.local", 4, 4.8),
            ("SUP-GREENVALE", "Greenvale Fresh Produce", "Owen Brooks", "dispatch@greenvalefarms.local", 2, 4.6),
            ("SUP-PACIFIC", "Pacific Roasters & Beverages", "Kenji Sato", "supply@pacificbev.local", 6, 4.7),
        ]
        suppliers = {}
        for code, name, contact, email, lead_days, rating in suppliers_spec:
            sup, _ = Supplier.objects.get_or_create(
                store=store,
                code=code,
                defaults={
                    "name": name,
                    "contact_person": contact,
                    "email": email,
                    "phone": "(503) 555-0190",
                    "default_lead_time_days": lead_days,
                    "rating": Decimal(str(rating)),
                },
            )
            suppliers[code] = sup

        today = timezone.now().date()
        products = []
        for idx, (sku, name, cat_name, brand, cost, price, base_lambda, tier) in enumerate(SYNTHETIC_CATALOG):
            cat, _ = Category.objects.get_or_create(
                name=cat_name,
                defaults={"slug": slugify(cat_name)},
            )
            if cat_name in ("Fresh Produce", "Dairy & Refrigerated"):
                sup = suppliers["SUP-GREENVALE"]
                expiry = today + timedelta(days=5 if idx % 3 == 0 else 18)
            elif cat_name == "Beverages":
                sup = suppliers["SUP-PACIFIC"]
                expiry = today + timedelta(days=140)
            else:
                sup = suppliers["SUP-HERITAGE"]
                expiry = None

            # Intentionally create varied stock health for realistic operations
            if idx == 1:
                stock = 0  # Out of stock
            elif idx in (3, 10, 11):
                stock = 9  # Low stock
            elif idx in (7, 16):
                stock = 245  # Overstock / slow moving
            else:
                stock = int(max(18, round(base_lambda * 14 * stock_multiplier)))

            min_stock = max(8, int(round(base_lambda * 3)))
            max_stock = max(80, int(round(base_lambda * 24)))

            prod = Product.objects.create(
                store=store,
                sku=sku,
                name=name,
                description=f"{brand} — curated retail product in {cat_name}.",
                category=cat,
                brand=brand,
                purchase_price=Decimal(str(cost)),
                selling_price=Decimal(str(price)),
                current_stock=stock,
                minimum_stock=min_stock,
                maximum_stock=max_stock,
                supplier=sup,
                expiry_date=expiry,
                is_active=True,
                is_synthetic=True,
            )
            products.append((prod, base_lambda))
            SupplierProduct.objects.get_or_create(
                supplier=sup,
                product=prod,
                defaults={
                    "supplier_sku": f"{sup.code[:3]}-{sku}",
                    "unit_cost": Decimal(str(cost)),
                    "lead_time_days": sup.default_lead_time_days,
                    "minimum_order_qty": 12,
                },
            )
            if stock > 0:
                InventoryTransaction.objects.create(
                    store=store,
                    product=prod,
                    transaction_type=InventoryTransaction.TYPE_STOCK_IN,
                    quantity_delta=stock,
                    stock_before=0,
                    stock_after=stock,
                    unit_cost=prod.purchase_price,
                    reference_type="Seed",
                    note="Opening store inventory balance",
                    created_by=actor,
                )

        # Create 1 pending PO and 1 received PO
        po_open = PurchaseOrder.objects.create(
            store=store,
            supplier=suppliers["SUP-GREENVALE"],
            po_number=f"PO-{store.code}-1001",
            status=PurchaseOrder.STATUS_ORDERED,
            order_date=today - timedelta(days=1),
            expected_delivery_date=today + timedelta(days=2),
            total_cost=Decimal("164.00"),
            notes="Scheduled weekly replenishment",
            created_by=actor,
        )
        PurchaseOrderItem.objects.create(
            purchase_order=po_open,
            product=products[3][0],
            quantity_ordered=40,
            unit_cost=products[3][0].purchase_price,
            line_total=Decimal("40") * products[3][0].purchase_price,
        )

        # Generate 35 days of realistic POS sales orders
        rng = np.random.default_rng(seed)
        now = timezone.now()
        with transaction.atomic():
            for d_back in range(35, 0, -1):
                sale_day = now - timedelta(days=d_back)
                orders_today = int(rng.integers(3, 6))
                for o_idx in range(orders_today):
                    chosen = rng.choice(len(products), size=int(rng.integers(2, 5)), replace=False)
                    subtotal = Decimal("0.00")
                    total_cogs = Decimal("0.00")
                    lines = []
                    for c_idx in chosen:
                        prod, lam = products[int(c_idx)]
                        qty = max(1, int(rng.poisson(max(1.0, lam * 0.35 * stock_multiplier))))
                        line_sub = (prod.selling_price * qty).quantize(Decimal("0.01"))
                        line_cog = (prod.purchase_price * qty).quantize(Decimal("0.01"))
                        subtotal += line_sub
                        total_cogs += line_cog
                        lines.append((prod, qty, line_sub, line_cog))

                    gross_profit = subtotal - total_cogs
                    sale = Sale.objects.create(
                        store=store,
                        invoice_number=f"INV-{store.code}-{sale_day.strftime('%y%m%d')}-{o_idx+1:02d}-{uuid.uuid4().hex[:4].upper()}",
                        sold_at=sale_day.replace(hour=10 + o_idx * 2, minute=15),
                        customer_name="Store POS Customer",
                        subtotal=subtotal,
                        discount_amount=Decimal("0.00"),
                        tax_amount=Decimal("0.00"),
                        total_amount=subtotal,
                        total_cogs=total_cogs,
                        gross_profit=gross_profit,
                        payment_status=Sale.PAYMENT_PAID,
                        payment_method=Sale.METHOD_CARD if o_idx % 2 == 0 else Sale.METHOD_CASH,
                        is_synthetic=True,
                        created_by=actor,
                    )
                    for prod, qty, line_sub, line_cog in lines:
                        SaleItem.objects.create(
                            sale=sale,
                            product=prod,
                            quantity=qty,
                            unit_selling_price=prod.selling_price,
                            unit_purchase_price=prod.purchase_price,
                            discount_amount=Decimal("0.00"),
                            line_subtotal=line_sub,
                            line_cogs=line_cog,
                            line_profit=line_sub - line_cog,
                        )

        # Import 120-day synthetic historical dataset & train local ML models
        generate_and_import_synthetic_dataset(store=store, days=120, user=actor)

        if not skip_ml:
            self.stdout.write(f"Training local Scikit-learn forecasting models for {store.code}...")
            train_store_forecasting_models(store=store, user=actor)
            generate_store_forecasts(store=store, horizon_days=30)

        compute_product_recommendations(store, persist=True)
        run_store_alert_scan(store)
