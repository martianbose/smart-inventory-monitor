from smart_inventory.analysis import calculate_position, classify_stock
from smart_inventory.models import Product


def test_stock_classification():
    assert classify_stock(0, 10) == "out-of-stock"
    assert classify_stock(8, 10) == "low-stock"
    assert classify_stock(11, 10) == "healthy"


def test_reorder_reaches_target():
    product = Product("SKU-1", "Part", "Parts", "Supplier", "A1", 2.5, 10, 30)
    position = calculate_position(product, 7)
    assert position.reorder_quantity == 23
    assert position.inventory_value == 17.5
