"""Where the synthetic catalog lives and how it is loaded."""

from pathlib import Path

from agent.catalog import Catalog
from agent.loader import load_programs, load_publications

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "synthetic"


def load_catalog(data_dir: Path) -> Catalog:
    """Load the catalog; a missing or invalid file raises with the file name in the message."""
    programs = load_programs(data_dir / "programs.jsonl")
    publications = load_publications(data_dir / "program_publications.jsonl", programs)
    return Catalog(programs, publications)
