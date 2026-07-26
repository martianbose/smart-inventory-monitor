from datetime import datetime, timezone

from fastapi.testclient import TestClient

from smart_inventory.api import app, default_repository
from smart_inventory.database import InventoryRepository


def client_for(tmp_path):
    repository = InventoryRepository(tmp_path / "api.db")
    repository.initialize()
    app.dependency_overrides[default_repository] = lambda: repository
    return TestClient(app)


def test_inventory_workflow(tmp_path):
    with client_for(tmp_path) as client:
        product = {
            "sku": "SKU-10",
            "name": "Packing Tape",
            "category": "Packaging",
            "supplier": "Supply Co",
            "location": "B-02",
            "unit_cost": 3.25,
            "reorder_point": 10,
            "target_stock": 40,
        }
        assert client.post("/products", json=product).status_code == 201
        movement = {
            "sku": "SKU-10",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "quantity": 8,
            "movement_type": "receipt",
            "reference": "PO-100",
        }
        assert client.post("/movements", json=movement).status_code == 201
        response = client.get("/inventory")
        assert response.status_code == 200
        item = response.json()["items"][0]
        assert item["status"] == "low-stock"
        assert item["reorder_quantity"] == 32


def test_dashboard_and_health(tmp_path):
    with client_for(tmp_path) as client:
        assert client.get("/").status_code == 200
        assert client.get("/health").json() == {"status": "ok"}


def test_issue_cannot_exceed_stock(tmp_path):
    with client_for(tmp_path) as client:
        client.post("/products", json={
            "sku": "SKU-11", "name": "Item", "category": "General",
            "supplier": "Supplier", "location": "A1", "unit_cost": 1,
            "reorder_point": 2, "target_stock": 10,
        })
        response = client.post("/movements", json={
            "sku": "SKU-11", "timestamp": datetime.now(timezone.utc).isoformat(),
            "quantity": -1, "movement_type": "issue", "reference": "SO-1",
        })
        assert response.status_code == 422
