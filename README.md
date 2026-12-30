# Banking Reports & Digital Strategy RAG Assistant

A Python project for querying annual reports with verifiable evidence and comparing digital strategy disclosures across reporting years. Initial case study: JPMorganChase / Chase.

**Status.** Phase 2 includes a keyword search over selected passages from the 2024 and 2025 reports. The original sample contains six 2025 passages. The `--two-year` option adds one 2024 passage about the group-wide LLM Suite rollout. Searches still select one year at a time. Vector retrieval and answer generation are planned.

## Scope

- Official JPMorganChase annual reports for reporting years 2024 and 2025.
- Group technology/AI/risk disclosures and Chase consumer banking material.
- Distinguish JPMorganChase group, US Consumer & Community Banking, and Chase UK / International Consumer Banking. Unknown scope stays unknown.
- Treat reporting year, publication date and the period of a quoted metric as separate information.
- English questions and answers first; source document, PDF page and supporting passage accompany factual answers in the planned application.

## Phase 1 setup

Python 3.11 or newer is sufficient for the current source-preparation scripts. Later model and service dependencies will be selected after a small hardware benchmark.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-phase1.txt
python scripts/prepare_sources.py --download
python scripts/audit_sources.py
python scripts/verify_phase1.py
```

`prepare_sources.py --download` downloads a report only when its PDF is missing. It records source URLs, retrieval timestamps, file sizes, page counts and SHA-256 hashes. Re-running it checks the existing snapshot instead of silently replacing documents. Deleting a PDF and downloading it again is still checked against its recorded hash.

On macOS, the downloader also loads OS-provided trusted certificate roots when available. HTTPS certificate and hostname verification remain enabled.

`audit_sources.py` extracts page-level text and creates keyword/page candidates. It does not perform final reading-order reconstruction, chunking, embedding, retrieval or answer generation. Printed page labels in general extraction remain unverified; reviewed evidence pages are recorded separately.

`verify_phase1.py` checks the downloaded hashes and reviewed evidence references. These are source and project-integrity checks, not model-quality scores.

## Phase 2 source-chunk pilot

DEV-001, DEV-002 and DEV-003 are the initial demo priorities. Source review also covers DEV-006. The remaining six development questions and a separate held-out test set still need work.

After the Phase 1 setup, run:

```bash
python scripts/prepare_pilot_chunks.py
python scripts/prepare_pilot_chunks.py --two-year
python -m unittest discover -s tests -v
```

The pilot reads the pinned PDF snapshot directly and writes raw pages, reviewed passages, source-linked chunks and a summary to `data/processed/phase2_pilot/`. The current six passages all fit below the default 180-word limit, yielding six chunks; overlapping splits are tested separately. Counts are whitespace-delimited words, not model tokens.

The second command reuses the six source boundaries and adds the reviewed passage from PDF page 62 (printed page 60) of the 2024 report. It writes seven chunks to `data/processed/phase2_two_year/` and leaves the original output in place. Source anchors, printed labels, business scope and typographic repairs are reviewed manually. Ingestion reads the PDFs independently of evaluation questions and answers. See [Phase 2 notes](docs/PHASE2_STATUS.md) for coverage and limitations.

## Search the pilot passages

From the repository root, use `--two-year` to select the larger sample and `--year` to filter results. Omitting `--two-year` selects the original six passages.

```bash
python scripts/keyword_search.py "What customer and balance figures does the 2025 report disclose for Chase UK?" --year 2025
python scripts/keyword_search.py "customers balances" --year 2025 --scope Chase_UK
python scripts/keyword_search.py "LLM Suite" --two-year --year 2024 --scope group
python scripts/keyword_search.py "customers balances" --two-year --year 2025 --scope Chase_UK
```

The search first selects the requested report year and optional exact business label. It ranks passages by the number of distinct query words found in the original passage text. The JSON results include the matched words, excerpt, business label, printed page and a link to the official PDF page. An empty list means the search found no matching passage in the selected pilot data. The retrieval checks and an example of a weak match are in [the pilot notes](evaluation/phase1_retrieval_notes.md).

## Files

- `data/source_manifest.json`: exact local source snapshot and official URLs.
- `data/pilot_passage_annotations.json`: reviewed source-span boundaries and metadata for the small Phase 2 pilot.
- `data/two_year_additions.json` adds the 2024 page reference, anchors and two line-break repairs.
- `data/raw/`: original PDFs, excluded from Git.
- `data/processed/`: generated text/audits, excluded from Git.
- `evaluation/dev_questions.json`: the initial development questions and their reviewed evidence. Never ingest evaluation answers into a future RAG index.
- `evaluation/evidence_review.json`: reviewed page references, text anchors and review notes for this source snapshot.
- `docs/PROJECT_PLAN.md`: development plan, architecture and later evaluation scope.
- `docs/PHASE1_STATUS.md`: source preparation and environment findings.
- `docs/PHASE2_STATUS.md`: the current pilot, explicit limits and remaining Phase 2 work.
- `evaluation/demo_priorities.json`: the three user-selected development questions; excluded from ingestion.
- `tests/`: source provenance, scope separation and footnote regression checks using the standard library.
- `docs/FIRST_10_QUESTIONS.md`: Chinese guide to the initial development questions.
- `scripts/`: reproducible source preparation and verification.

## Planned sequence

1. Source scope, exact report versions and initial evidence questions.
2. Reliable extraction, section-aware chunks and scope metadata.
3. Dense retrieval and cited answer baseline.
4. Fixed development/test split and evaluation.
5. BM25/RRF and reranking comparison.
6. FastAPI, Streamlit, testing, Docker/CI and demo.

LoRA and complex financial-table reasoning are later experiments, dependent on a measured need.

## References and source handling

Architecture reference: [choeyunbeom/arxiv_rag_system](https://github.com/choeyunbeom/arxiv_rag_system). This implementation was written for this project; no source code from that repository has been copied.

Annual reports remain their respective owner's material. Raw PDFs and generated full-text exports are kept outside Git tracking; official download URLs and local preparation scripts are provided. This is an independent learning/portfolio project.
