"""Filter annual report passages by report year and business scope."""

import argparse
import json
from collections.abc import Iterator
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CHUNKS = PROJECT_ROOT / "data/processed/phase2_pilot/chunks.jsonl"
TWO_YEAR_CHUNKS = PROJECT_ROOT / "data/processed/phase2_two_year/chunks.jsonl"


def chunk_path(two_year: bool) -> Path:
    """Select the same sample for both the filter and keyword search commands."""
    path = TWO_YEAR_CHUNKS if two_year else DEFAULT_CHUNKS
    if not path.is_file():
        flag = " --two-year" if two_year else ""
        raise SystemExit(f"Missing {path}. Run python scripts/prepare_pilot_chunks.py{flag} first.")
    return path


def iter_chunks(
    path: Path, report_year: int | None = None, entity_scope: str | None = None
) -> Iterator[dict]:
    """Stream matching chunks in file order. Omitted filters accept all values."""
    with path.open(encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)
            if report_year is not None and chunk["report_year"] != report_year:
                continue
            if entity_scope is not None and chunk["entity_scope"] != entity_scope:
                continue
            yield chunk


def print_filtered_chunks(path: Path, report_year: int, entity_scope: str) -> None:
    found = False
    for chunk in iter_chunks(path, report_year, entity_scope):
        print(chunk["passage_id"], chunk["pdf_page_number"])
        print(chunk["chunk_text"])
        found = True
    if not found:
        print(f"No chunks found for {entity_scope} in {report_year}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--scope", default="Chase_UK")
    parser.add_argument("--two-year", action="store_true", help="Read the combined 2024 and 2025 sample")
    args = parser.parse_args()
    print_filtered_chunks(chunk_path(args.two_year), args.year, args.scope)
