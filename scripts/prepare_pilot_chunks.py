"""Build traceable chunks from reviewed PDF source spans, never evaluation answers.

The original pilot covers two pages from 2025. Use --two-year to add the
reviewed 2024 passage in a separate output directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import unicodedata

from pypdf import PdfReader


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_span(raw: str, start_anchor: str, end_anchor: str) -> tuple[int, int]:
    def unique(anchor: str) -> re.Match:
        pattern = re.escape(anchor).replace(r"\ ", r"\s+")
        matches = list(re.finditer(pattern, raw))
        if len(matches) != 1:
            raise ValueError(f"Source anchor must match exactly once: {anchor!r}; found {len(matches)}")
        return matches[0]
    first, last = unique(start_anchor), unique(end_anchor)
    if first.start() >= last.end():
        raise ValueError("End anchor precedes start anchor")
    return first.start(), last.end()


def clean_text(raw: str, repairs: list[dict]) -> tuple[str, list[dict]]:
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", raw)).strip()
    applied = []
    for rule in repairs:
        count = text.count(rule["from"])
        if count:
            text = text.replace(rule["from"], rule["to"])
            applied.append({**rule, "occurrences": count})
    return text, applied


def word_chunks(text: str, max_words: int = 180, overlap_words: int = 30) -> list[dict]:
    if max_words <= 0 or not 0 <= overlap_words < max_words:
        raise ValueError("Require max_words > overlap_words >= 0")
    words = list(re.finditer(r"\S+", text))
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        char_start, char_end = words[start].start(), words[end - 1].end()
        chunks.append({"word_start": start, "word_end": end,
                       "clean_char_start": char_start, "clean_char_end": char_end,
                       "chunk_text": text[char_start:char_end]})
        if end == len(words):
            break
        start = end - overlap_words
    return chunks


def build(root: Path, annotations_path: Path, output: Path,
          max_words: int = 180, overlap_words: int = 30, *,
          additions_path: Path | None = None) -> dict:
    annotations = json.loads(annotations_path.read_text())
    if additions_path is not None:
        # Reuse the six reviewed 2025 boundaries without copying them into a second file.
        additions = json.loads(additions_path.read_text(encoding="utf-8"))
        if additions["base_corpus_version"] != annotations["corpus_version"]:
            raise ValueError("Additions require a different base corpus version")
        annotations["corpus_version"] = additions["corpus_version"]
        annotations["documents"].extend(additions["documents"])
        annotations["passages"].extend(additions["passages"])
    extractor_version = version("pypdf")
    if extractor_version != annotations["extractor_version"]:
        raise ValueError("Use the pinned project pypdf version to reproduce source offsets")
    sources = {s["document_id"]: s for s in json.loads((root / "data/source_manifest.json").read_text())["sources"]}
    declared = {d["document_id"]: d["sha256"] for d in annotations["documents"]}
    readers = {}
    for document_id, expected in declared.items():
        source = sources[document_id]
        pdf = root / source["local_path"]
        if source["sha256"] != expected or sha256(pdf.read_bytes()) != expected:
            raise ValueError("PDF snapshot does not match reviewed source annotations")
        readers[document_id] = PdfReader(pdf)
    ids = [p["passage_id"] for p in annotations["passages"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate source passage ID")
    pages = {}
    passages, chunks = [], []
    occupied = {}
    for item in annotations["passages"]:
        document_id = item["document_id"]
        number = item["pdf_page_number"]
        key = (document_id, number)
        if key not in pages:
            reader = readers[document_id]
            if not 1 <= number <= len(reader.pages):
                raise ValueError("PDF page out of range")
            raw = reader.pages[number - 1].extract_text() or ""
            pages[key] = {"document_id": document_id, "pdf_page_number": number,
                          "extractor": "pypdf", "extractor_version": extractor_version,
                          "extraction_mode": "plain", "raw_text_sha256": sha256(raw.encode()), "raw_text": raw}
        page = pages[key]
        raw = page["raw_text"]
        start, end = source_span(raw, item["start_anchor"], item["end_anchor"])
        if any(start < previous_end and previous_start < end for previous_start, previous_end in occupied.get(key, [])):
            raise ValueError("Reviewed source passages overlap")
        occupied.setdefault(key, []).append((start, end))
        excerpt = raw[start:end]
        # Keep page-specific line-break repairs local to the reviewed passage.
        text, repairs = clean_text(excerpt, item.get("typographic_repairs", annotations["typographic_repairs"]))
        if item["scope_anchor"] not in text:
            raise ValueError("Declared scope has no matching source anchor")
        source = sources[document_id]
        common = {"corpus_version": annotations["corpus_version"], "passage_id": item["passage_id"],
                  "document_id": document_id, "document_sha256": source["sha256"],
                  "source_url": source["source_url"], "report_year": source["report_year"],
                  "retrieved_at": source.get("retrieved_at"), "publication_date": source.get("publication_date"),
                  "pdf_page_index": number - 1, "pdf_page_number": number,
                  "printed_page_label": item["printed_page_label"],
                  "printed_page_label_status": "visually_reviewed",
                  "letter_id": item["letter_id"], "section_path": item["section_path"],
                  "role": item["role"], "entity_scope": item["entity_scope"], "geography": item["geography"],
                  "scope_evidence": item["scope_anchor"], "annotation_status": annotations["status"],
                  "footnote_refs": item["footnote_refs"], "footnote_number": item.get("footnote_number"),
                  "temporal_context": item.get("temporal_context"),
                  "raw_page_text_sha256": page["raw_text_sha256"], "source_span_unit": "unicode_codepoints",
                  "source_span_level": "passage",
                  "source_char_start": start, "source_char_end": end,
                  "extractor": "pypdf", "extractor_version": extractor_version}
        passage = {**common, "source_excerpt": excerpt, "clean_text": text, "applied_repairs": repairs}
        passages.append(passage)
        for index, part in enumerate(word_chunks(text, max_words, overlap_words)):
            identity = json.dumps([annotations["corpus_version"], source["sha256"], number,
                                   item["passage_id"], index, part["chunk_text"]], ensure_ascii=False).encode()
            chunks.append({**common, **part, "chunk_index": index,
                           "clean_char_offsets_reference": "cleaned_passage",
                           "chunk_id": "chunk_" + sha256(identity)[:24]})
    notes = {(p["document_id"], p["letter_id"], p["footnote_number"]): p["passage_id"]
             for p in passages if p["role"] == "footnote"}
    if len(notes) != sum(p["role"] == "footnote" for p in passages):
        raise ValueError("Duplicate footnote number inside a letter")
    for record in passages + chunks:
        record["linked_passage_ids"] = []
        for number in record["footnote_refs"]:
            key = (record["document_id"], record["letter_id"], number)
            if key not in notes:
                raise ValueError("Missing cross-page footnote target")
            record["linked_passage_ids"].append(notes[key])
        record["linked_chunk_ids"] = [c["chunk_id"] for c in chunks if c["passage_id"] in record["linked_passage_ids"]]
    if len({c["chunk_id"] for c in chunks}) != len(chunks):
        raise ValueError("Duplicate chunk ID")
    coverage = f"{len(passages)} manually selected passages. Other passages are outside this sample."
    # Keep the original six-passage summary reproducible, including its wording.
    if annotations["corpus_version"] == "phase2-pilot-v1" and len(passages) == 6:
        coverage = "Six manually selected passages only; not automatic full-corpus extraction."
    summary = {"corpus_version": annotations["corpus_version"], "status": "reviewed_source_pilot_only",
               "reviewed_pages": len(pages), "source_passages": len(passages), "chunks": len(chunks),
               "scopes": dict(Counter(c["entity_scope"] for c in chunks)),
               "max_words": max_words, "overlap_words": overlap_words,
               "annotations_sha256": sha256(annotations_path.read_bytes()),
               "evaluation_files_ingested": False, "search_index_created": False,
               "limitations": [coverage,
                               "Other pages, chart artifacts and general reading-order reconstruction remain pending.",
                               "Word counts are not model token counts; no retrieval or LLM quality measured."]}
    if additions_path is not None:
        summary["additional_annotations_sha256"] = sha256(additions_path.read_bytes())
    output.mkdir(parents=True, exist_ok=True)
    for filename, records in (("raw_pages.jsonl", pages.values()), ("passages.jsonl", passages), ("chunks.jsonl", chunks)):
        (output / filename).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    (output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--annotations", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--two-year", action="store_true", help="Include the 2024 group LLM Suite passage")
    parser.add_argument("--max-words", type=int, default=180)
    parser.add_argument("--overlap-words", type=int, default=30)
    args = parser.parse_args()
    annotations = args.annotations or args.root / "data/pilot_passage_annotations.json"
    additions = args.root / "data/two_year_additions.json" if args.two_year else None
    folder = "phase2_two_year" if args.two_year else "phase2_pilot"
    output = args.output or args.root / "data/processed" / folder
    print(json.dumps(build(args.root, annotations, output, args.max_words, args.overlap_words,
                           additions_path=additions), indent=2))
