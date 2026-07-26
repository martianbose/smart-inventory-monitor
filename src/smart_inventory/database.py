"""SQLite persistence for products and stock movements."""

import sqlite3
from datetime import datetime
from pathlib import Path

from .analysis import calculate_position
from .models import InventoryPosition, Product, StockMovement


class InventoryRepository:
    def __init__(self, database_path: str | Path = "smart_inventory.db") -> None:
        self.database_path = str(database_path)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS products (
                    sku TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    supplier TEXT NOT NULL,
                    location TEXT NOT NULL,
                    unit_cost REAL NOT NULL CHECK (unit_cost >= 0),
                    reorder_point INTEGER NOT NULL CHECK (reorder_point >= 0),
                    target_stock INTEGER NOT NULL CHECK (target_stock >= reorder_point)
                );
                CREATE TABLE IF NOT EXISTS stock_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sku TEXT NOT NULL REFERENCES products(sku),
                    recorded_at TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK (quantity != 0),
                    movement_type TEXT NOT NULL CHECK (movement_type IN ('receipt', 'issue', 'adjustment')),
                    reference TEXT NOT NULL,
                    UNIQUE (sku, recorded_at, reference)
                );
                CREATE INDEX IF NOT EXISTS movement_sku_time
                    ON stock_movements (sku, recorded_at);
                """
            )

    def add_product(self, product: Product) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO products
                    (sku, name, category, supplier, location, unit_cost, reorder_point, target_stock)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    product.sku,
                    product.name,
                    product.category,
                    product.supplier,
                    product.location,
                    product.unit_cost,
                    product.reorder_point,
                    product.target_stock,
                ),
            )

    def add_movement(self, movement: StockMovement) -> None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(SUM(quantity), 0) AS quantity FROM stock_movements WHERE sku = ?",
                (movement.sku,),
            ).fetchone()
            if int(row["quantity"]) + movement.quantity < 0:
                raise ValueError("Movement would make stock negative.")
            connection.execute(
                """
                INSERT INTO stock_movements (sku, recorded_at, quantity, movement_type, reference)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    movement.sku,
                    movement.timestamp.isoformat(),
                    movement.quantity,
                    movement.movement_type,
                    movement.reference,
                ),
            )

    def products(self) -> list[Product]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [self._product(row) for row in rows]

    def product(self, sku: str) -> Product | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM products WHERE sku = ?", (sku,)).fetchone()
        return self._product(row) if row else None

    def positions(self) -> list[InventoryPosition]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT p.*, COALESCE(SUM(m.quantity), 0) AS quantity
                FROM products p
                LEFT JOIN stock_movements m ON m.sku = p.sku
                GROUP BY p.sku
                ORDER BY p.name
                """
            ).fetchall()
        return [calculate_position(self._product(row), int(row["quantity"])) for row in rows]

    def movements(self, sku: str | None = None, limit: int = 100) -> list[StockMovement]:
        query = "SELECT sku, recorded_at, quantity, movement_type, reference FROM stock_movements"
        parameters: tuple[object, ...]
        if sku:
            query += " WHERE sku = ?"
            parameters = (sku, limit)
        else:
            parameters = (limit,)
        query += " ORDER BY recorded_at DESC LIMIT ?"
        with self.connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [
            StockMovement(
                sku=row["sku"],
                timestamp=datetime.fromisoformat(row["recorded_at"]),
                quantity=int(row["quantity"]),
                movement_type=row["movement_type"],
                reference=row["reference"],
            )
            for row in rows
        ]

    @staticmethod
    def _product(row: sqlite3.Row) -> Product:
        return Product(
            sku=row["sku"],
            name=row["name"],
            category=row["category"],
            supplier=row["supplier"],
            location=row["location"],
            unit_cost=float(row["unit_cost"]),
            reorder_point=int(row["reorder_point"]),
            target_stock=int(row["target_stock"]),
        )
