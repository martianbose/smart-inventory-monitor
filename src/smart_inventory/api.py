"""FastAPI service for inventory control."""

import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from .database import InventoryRepository
from .demo import seed_demo
from .models import Product, StockMovement


class ProductInput(BaseModel):
    sku: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    supplier: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=40)
    unit_cost: float = Field(ge=0)
    reorder_point: int = Field(ge=0)
    target_stock: int = Field(ge=0)

    @model_validator(mode="after")
    def target_covers_reorder_point(self):
        if self.target_stock < self.reorder_point:
            raise ValueError("target_stock must be at least reorder_point")
        return self


class MovementInput(BaseModel):
    sku: str = Field(min_length=1, max_length=40)
    timestamp: datetime
    quantity: int
    movement_type: str
    reference: str = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def valid_movement(self):
        if self.quantity == 0:
            raise ValueError("quantity cannot be zero")
        if self.movement_type not in {"receipt", "issue", "adjustment"}:
            raise ValueError("movement_type must be receipt, issue, or adjustment")
        if self.movement_type == "receipt" and self.quantity < 0:
            raise ValueError("receipts must have a positive quantity")
        if self.movement_type == "issue" and self.quantity > 0:
            raise ValueError("issues must have a negative quantity")
        return self


def default_repository() -> InventoryRepository:
    repository = InventoryRepository(Path(os.environ.get("SMART_INVENTORY_DB", "smart_inventory.db")))
    repository.initialize()
    return repository


def position_payload(position) -> dict[str, object]:
    product = position.product
    return {
        "sku": product.sku,
        "name": product.name,
        "category": product.category,
        "supplier": product.supplier,
        "location": product.location,
        "unit_cost": product.unit_cost,
        "reorder_point": product.reorder_point,
        "target_stock": product.target_stock,
        "quantity_on_hand": position.quantity_on_hand,
        "inventory_value": position.inventory_value,
        "status": position.status,
        "reorder_quantity": position.reorder_quantity,
    }


@asynccontextmanager
async def lifespan(_: FastAPI):
    repository = default_repository()
    seed_demo(repository)
    yield


app = FastAPI(
    title="Smart Inventory Monitor API",
    version="0.1.0",
    description="Track products and stock movements, detect shortages, and recommend replenishment.",
    lifespan=lifespan,
)
web_directory = Path(__file__).with_name("web")
app.mount("/assets", StaticFiles(directory=web_directory), name="assets")


@app.get("/", response_class=FileResponse)
def dashboard() -> FileResponse:
    return FileResponse(web_directory / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/inventory")
def inventory(repository: InventoryRepository = Depends(default_repository)) -> dict[str, object]:
    positions = repository.positions()
    return {
        "items": [position_payload(item) for item in positions],
        "summary": {
            "product_count": len(positions),
            "units_on_hand": sum(item.quantity_on_hand for item in positions),
            "inventory_value": round(sum(item.inventory_value for item in positions), 2),
            "low_stock_count": sum(item.status == "low-stock" for item in positions),
            "out_of_stock_count": sum(item.status == "out-of-stock" for item in positions),
        },
    }


@app.post("/products", status_code=201)
def create_product(
    payload: ProductInput,
    repository: InventoryRepository = Depends(default_repository),
) -> dict[str, object]:
    try:
        repository.add_product(Product(**payload.model_dump()))
    except sqlite3.IntegrityError as error:
        raise HTTPException(status_code=409, detail="This SKU already exists.") from error
    return payload.model_dump()


@app.get("/movements")
def movements(
    sku: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    repository: InventoryRepository = Depends(default_repository),
) -> dict[str, object]:
    if sku and repository.product(sku) is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return {
        "movements": [
            {
                "sku": item.sku,
                "timestamp": item.timestamp,
                "quantity": item.quantity,
                "movement_type": item.movement_type,
                "reference": item.reference,
            }
            for item in repository.movements(sku, limit)
        ]
    }


@app.post("/movements", status_code=201)
def create_movement(
    payload: MovementInput,
    repository: InventoryRepository = Depends(default_repository),
) -> dict[str, object]:
    if repository.product(payload.sku) is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    try:
        repository.add_movement(StockMovement(**payload.model_dump()))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.IntegrityError as error:
        raise HTTPException(status_code=409, detail="This movement already exists.") from error
    return payload.model_dump()


@app.post("/demo/reset")
def reset_demo(repository: InventoryRepository = Depends(default_repository)) -> dict[str, int]:
    created = seed_demo(repository)
    return {"products_created": created}


@app.get("/inventory/export.csv")
def export_inventory(repository: InventoryRepository = Depends(default_repository)) -> Response:
    header = "sku,name,category,supplier,location,quantity_on_hand,unit_cost,inventory_value,status,reorder_quantity"
    rows = [header]
    for item in repository.positions():
        product = item.product
        values = (
            product.sku, product.name, product.category, product.supplier, product.location,
            item.quantity_on_hand, product.unit_cost, item.inventory_value, item.status,
            item.reorder_quantity,
        )
        rows.append(",".join(f'"{value}"' if "," in str(value) else str(value) for value in values))
    return Response("\n".join(rows), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=inventory.csv"})
