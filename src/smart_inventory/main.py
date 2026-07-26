"""Command-line entry point."""

import argparse
import os

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart Inventory Monitor")
    parser.add_argument("command", choices=["serve"])
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args()
    uvicorn.run("smart_inventory.api:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
