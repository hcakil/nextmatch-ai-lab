import argparse
import sys
from pathlib import Path

from agent.loader import CatalogLoadError

from mcp_server.server import DEFAULT_DATA_DIR, build_server, load_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcp_server", description="Read-only MCP server over the synthetic program catalog (stdio)."
    )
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
        # stdout belongs to the protocol; errors go to stderr.
        print(f"error: {error}", file=sys.stderr)
        return 2

    build_server(catalog).run(transport="stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
