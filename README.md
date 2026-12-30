# Banking Reports RAG · Evidence retrieval

Search JPMorganChase annual reports by **reporting year** and **business scope**. This Python command-line tool returns ranked passages with matching words, source links and both PDF and printed page numbers.

**What works today** — Keyword search over seven reviewed passages from three pages of the 2024 and 2025 reports. Each query selects one year. Dense retrieval, generated answers and automated year-over-year comparisons are [planned](docs/PROJECT_PLAN.md).

[Run the search](#run-the-search) · [Try offline tests](#try-offline-tests) · [Inspect retrieval results](evaluation/README.md) · [Trace a passage](docs/DATA_PROCESSING.md)

## A banking disclosure can change scope mid-page

[Page 57 of the 2025 report](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf#page=57) discusses both Chase UK banking customers and personal investing clients. A page-level filter could mix bank balances with investment assets. The search assigns a business label to each passage and applies the filter before ranking.

| Query | Year | Business scope | Observed result |
| --- | --- | --- | --- |
| `customers balances` | 2025 | `Chase_UK` | `chase-uk-bank-metrics` · PDF 57, printed 55 |
| `LLM Suite` | 2024 | `group` | `group-llm-suite` · [PDF 62](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2024.pdf#page=62), printed 60 |
| `LLM Suite` | 2024 | `Chase_UK` | `[]` · the available passage describes the group as a whole |

An empty result indicates that the selected sample has no matching passage. It cannot establish whether UK employees used the product.

## Try offline tests

From a checkout of this repository, run five tests with Python 3.11 or later. They use small synthetic passages and the standard library, so they work without downloading PDFs or installing packages.

```bash
python3 -m unittest discover -s tests -p 'test_filter_chunks.py' -v
python3 -m unittest discover -s tests -p 'test_keyword_search.py' -v
```

## Run the search

Run these commands from the repository root on macOS or Linux. The first run downloads the two official PDFs and verifies their hashes. Search then runs locally without a model, API key or database.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-phase1.txt
python scripts/prepare_sources.py --download
python scripts/verify_phase1.py
python scripts/prepare_pilot_chunks.py --two-year
```

Reproduce the three examples above with the virtual environment active.

```bash
python scripts/keyword_search.py "customers balances" --two-year --year 2025 --scope Chase_UK
python scripts/keyword_search.py "LLM Suite" --two-year --year 2024 --scope group
python scripts/keyword_search.py "LLM Suite" --two-year --year 2024 --scope Chase_UK
```

`--two-year` selects the combined sample. `--year` selects one report year within it. Omit `--scope` to compare results across businesses. To reproduce the original six passages, run `python scripts/prepare_pilot_chunks.py` and omit `--two-year` from the query.

## How it works

```mermaid
flowchart LR
    A["Official PDFs"] --> B["Verify hashes and extract text"]
    C["Reviewed passage boundaries"] --> D["Build chunks with source metadata"]
    B --> D
    D --> E["Filter by year and business"]
    E --> F["Rank by distinct keyword matches"]
    F --> G["Return passages and PDF links"]
```

The source audit found text on all 736 pages. Extracting text can still break the reading order or repeat chart labels. On [one chart page](docs/DATA_PROCESSING.md#comparing-pdf-extractors), pypdf returned a single growth label six times and PyMuPDF returned it once. Both inserted a heading into a sentence. The searchable sample uses reviewed boundaries and keeps the original excerpts for inspection.

## Test the report data

After preparing the PDFs, run the full suite.

```bash
python -m unittest discover -s tests -v
```

The suite checks passage provenance, business boundaries, cross-page footnotes, keyword ranking and the [three scoped examples](evaluation/README.md). To include the optional PDF comparison tests, install `requirements-compare.txt` before running the suite. Tests that require PyMuPDF skip when it is absent.

## Technical documentation

| Guide | What it covers |
| --- | --- |
| [Source audit](docs/SOURCE_AUDIT.md) | Report versions, page numbering and reproducible text checks |
| [Data processing](docs/DATA_PROCESSING.md) | Passage boundaries, cleaning, chunk IDs, footnote links and PDF extraction |
| [Retrieval results](evaluation/README.md) | A ranking error, a scope filter that resolves it and a missing-year case |
| [Project plan](docs/PROJECT_PLAN.md) | Proposed RAG architecture, evaluation design and delivery milestones |

## Sources and attribution

This independent project uses [official annual reports](data/source_manifest.json). The PDFs and generated text stay local. The repository includes source references, annotations and code for reproducing the examples.

The [arXiv RAG System](https://github.com/choeyunbeom/arxiv_rag_system) informed the planned retrieval experiments. The implementation here was written independently for banking disclosures.
