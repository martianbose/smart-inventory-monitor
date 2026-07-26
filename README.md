# Smart Inventory Monitor

A portfolio-ready inventory control system for retailers, warehouses,
restaurants, manufacturers, pharmacies, and growing operations.

## What it does

- Maintains a searchable product catalog with suppliers and storage locations
- Records receipts, issues, and inventory adjustments
- Calculates stock on hand and total inventory value
- Detects low-stock and out-of-stock products
- Recommends reorder quantities based on target stock levels
- Provides an auditable stock-movement history
- Exports the current inventory position as CSV
- Exposes a documented REST API and responsive web dashboard

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"
smart-inventory serve
```

Open:

- Dashboard: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

The application automatically creates six realistic demonstration products on
the first start.

## Test

```bash
pytest
```

## Main API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/inventory` | Current stock positions and summary |
| `POST` | `/products` | Create a catalog product |
| `GET` | `/movements` | Review stock movement history |
| `POST` | `/movements` | Record a receipt, issue, or adjustment |
| `GET` | `/inventory/export.csv` | Download inventory as CSV |
| `GET` | `/health` | Service health check |

## Deployment

`render.yaml` is included for a Render Blueprint deployment. The free
demonstration configuration stores SQLite data in temporary storage, so it can
reset after a service restart. A production version should use PostgreSQL,
authentication, role-based access, and scheduled backups.
