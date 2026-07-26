# Architecture

The browser dashboard calls a FastAPI service over JSON. The service validates
products and stock movements, while the repository stores them in SQLite.
Inventory positions are calculated from the movement ledger so every quantity
can be traced back to a receipt, issue, or adjustment.

```text
Responsive dashboard
        |
        v
FastAPI endpoints and validation
        |
        v
Inventory rules and reorder calculations
        |
        v
SQLite products and stock-movement ledger
```

The included `render.yaml` deploys the same application as a public Render web
service. The free demonstration deployment uses temporary SQLite storage.
