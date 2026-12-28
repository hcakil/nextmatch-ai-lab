import argparse
import os
import sys
from pathlib import Path

import uvicorn
from agent.loader import CatalogLoadError

from chat.app import create_app
from chat.data import DEFAULT_DATA_DIR, load_catalog
from chat.limits import LimitConfigError, cors_origins_from_env, limits_from_env
from chat.logs import setup_logging
from chat.tracing import MissingTracingCredentialsError, build_tracer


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

    try:
        tracer = build_tracer()
    except MissingTracingCredentialsError as error:
        # The message names the missing variables, never their values.
        print(f"error: {error}", file=sys.stderr)
        return 2

    try:
        limits, hops = limits_from_env()
    except LimitConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    setup_logging()
    app = create_app(catalog, tracer=tracer, limits=limits, trusted_proxy_hops=hops, cors_origins=cors_origins_from_env(), review=os.environ.get("CHAT_REVIEW") == "1")
    # One worker: the sessions live in this process's memory.
    uvicorn.run(app, host=args.host, port=args.port, proxy_headers=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
