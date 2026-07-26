"""Inventory domain models."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Product:
    sku: str
    name: str
    category: str
    supplier: str
    location: str
    unit_cost: float
    reorder_point: int
    target_stock: int


@dataclass(frozen=True, slots=True)
class StockMovement:
    sku: str
    timestamp: datetime
    quantity: int
    movement_type: str
    reference: str


@dataclass(frozen=True, slots=True)
class InventoryPosition:
    product: Product
    quantity_on_hand: int
    inventory_value: float
    status: str
    reorder_quantity: int
