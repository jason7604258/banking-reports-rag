"""Find passages by matching English query words against annual report text."""

import argparse
import json
import re
from pathlib import Path

from filter_chunks import DEFAULT_CHUNKS, iter_chunks


STOP_WORDS = set(
    "a an and are as at be by did do does for from had has have how in is it "
    "of on or s that the their there these this to was were what which with".split()
)


def keywords(text: str) -> set[str]:
    # Dotted initials in the PDF (e.g. U.K.) should also match the query "UK".
    text = re.sub(r"\b(?:[a-z]\.){2,}", lambda m: m.group().replace(".", ""), text.lower())
    # A set counts each word once. Drop common words like "the" before comparing texts.
    return set(re.findall(r"[a-z0-9]+", text)) - STOP_WORDS


def search_chunks(
    question: str, path: Path, *, report_year: int, entity_scope: str | None = None
) -> list[dict]:
    query_words = keywords(question)
    if not query_words:
        return []

    results = []
    for chunk in iter_chunks(path, report_year, entity_scope):
        # The filters select eligible passages. The intersection gives the words shared with this passage.
        matched = query_words.intersection(keywords(chunk["chunk_text"]))
        if matched:
            # Keep the original text and page link so the reader can check the evidence.
            results.append({
                "passage_id": chunk["passage_id"],
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "report_year": chunk["report_year"],
                "entity_scope": chunk["entity_scope"],
                "pdf_page_number": chunk["pdf_page_number"],
                "printed_page_label": chunk["printed_page_label"],
                "page_url": f'{chunk["source_url"]}#page={chunk["pdf_page_number"]}',
                "matched_words": sorted(matched),
                "chunk_text": chunk["chunk_text"],
            })

    # More distinct shared words rank first. Tied passages keep their order in the file.
    results.sort(key=lambda hit: len(hit["matched_words"]), reverse=True)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="English search terms or a question")
    parser.add_argument("--year", type=int, required=True, help="report year to search")
    parser.add_argument("--scope", help="optional exact business label, e.g. Chase_UK")
    args = parser.parse_args()
    if not DEFAULT_CHUNKS.is_file():
        parser.exit(1, "Pilot passages are missing. Run scripts/prepare_pilot_chunks.py first.\n")
    hits = search_chunks(args.question, DEFAULT_CHUNKS, report_year=args.year, entity_scope=args.scope)
    print(json.dumps(hits, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
