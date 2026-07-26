from datetime import datetime, timezone

import pytest

from smart_inventory.database import InventoryRepository
from smart_inventory.models import Product, StockMovement


def test_repository_tracks_stock(tmp_path):
    repository = InventoryRepository(tmp_path / "inventory.db")
    repository.initialize()
    repository.add_product(Product("SKU-1", "Part", "Parts", "Supplier", "A1", 4.0, 5, 20))
    repository.add_movement(StockMovement("SKU-1", datetime.now(timezone.utc), 12, "receipt", "PO-1"))
    position = repository.positions()[0]
    assert position.quantity_on_hand == 12
    assert position.status == "healthy"
    assert position.inventory_value == 48.0


def test_repository_prevents_negative_stock(tmp_path):
    repository = InventoryRepository(tmp_path / "inventory.db")
    repository.initialize()
    repository.add_product(Product("SKU-1", "Part", "Parts", "Supplier", "A1", 4.0, 5, 20))
    with pytest.raises(ValueError, match="negative"):
        repository.add_movement(StockMovement("SKU-1", datetime.now(timezone.utc), -1, "issue", "SO-1"))
