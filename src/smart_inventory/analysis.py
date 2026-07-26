"""Inventory status and replenishment calculations."""

from .models import InventoryPosition, Product


def classify_stock(quantity: int, reorder_point: int) -> str:
    if quantity <= 0:
        return "out-of-stock"
    if quantity <= reorder_point:
        return "low-stock"
    return "healthy"


def calculate_position(product: Product, quantity: int) -> InventoryPosition:
    status = classify_stock(quantity, product.reorder_point)
    reorder_quantity = max(0, product.target_stock - quantity) if status != "healthy" else 0
    return InventoryPosition(
        product=product,
        quantity_on_hand=quantity,
        inventory_value=round(quantity * product.unit_cost, 2),
        status=status,
        reorder_quantity=reorder_quantity,
    )
