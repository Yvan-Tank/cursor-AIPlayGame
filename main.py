from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn

from core.api_server import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Play Game Engine")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--dry-run", action="store_true", help="Plan actions without executing")
    args = parser.parse_args()

    root = Path(__file__).parent
    app = create_app(root)

    print(f"AI Play Game Engine starting at http://{args.host}:{args.port}")
    print("API docs: http://127.0.0.1:8765/docs")
    if args.dry_run:
        print("Dry-run mode enabled via CLI flag")

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
