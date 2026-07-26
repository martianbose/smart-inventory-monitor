"""Realistic demonstration inventory."""

from datetime import datetime, timedelta, timezone

from .database import InventoryRepository
from .models import Product, StockMovement


DEMO_PRODUCTS = (
    Product("EL-1042", "Wireless Barcode Scanner", "Electronics", "Nexa Supply", "A-03-02", 74.50, 12, 40),
    Product("PK-2208", "Kraft Shipping Box · M", "Packaging", "PackWorks", "B-01-06", 1.85, 80, 300),
    Product("SA-3810", "Nitrile Safety Gloves", "Safety", "SafeHands Co.", "C-02-01", 8.20, 24, 100),
    Product("OP-4401", "Thermal Label Roll", "Operations", "LabelCore", "A-01-04", 5.60, 30, 120),
    Product("MT-5514", "Conveyor Drive Belt", "Maintenance", "Motion Parts", "D-04-02", 128.00, 4, 12),
    Product("CL-6632", "Surface Cleaner 5L", "Cleaning", "PureFacility", "C-05-03", 18.90, 8, 30),
)


def seed_demo(repository: InventoryRepository) -> int:
    if repository.products():
        return 0
    now = datetime.now(timezone.utc).replace(microsecond=0)
    quantities = (31, 64, 0, 108, 3, 21)
    for index, (product, quantity) in enumerate(zip(DEMO_PRODUCTS, quantities, strict=True)):
        repository.add_product(product)
        repository.add_movement(
            StockMovement(
                sku=product.sku,
                timestamp=now - timedelta(days=8 - index),
                quantity=max(quantity + 20, 20),
                movement_type="receipt",
                reference=f"PO-DEMO-{index + 1:03}",
            )
        )
        issued = max(quantity + 20, 20) - quantity
        if issued:
            repository.add_movement(
                StockMovement(
                    sku=product.sku,
                    timestamp=now - timedelta(days=2, hours=index),
                    quantity=-issued,
                    movement_type="issue",
                    reference=f"SO-DEMO-{index + 1:03}",
                )
            )
    return len(DEMO_PRODUCTS)
