import argparse
import sys
from pathlib import Path

import uvicorn
from agent.loader import CatalogLoadError

from chat.app import create_app
from chat.data import DEFAULT_DATA_DIR, load_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="chat", description="Chat service over the synthetic program catalog.")
    parser.add_argument("--host", default="127.0.0.1", help="Address to listen on (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000).")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Folder with programs.jsonl and program_publications.jsonl (default: data/synthetic).",
    )
    args = parser.parse_args(argv)

    try:
        catalog = load_catalog(args.data_dir)
    except (CatalogLoadError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    # One worker: the sessions live in this process's memory.
    uvicorn.run(create_app(catalog), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
