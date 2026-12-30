# Banking Reports & Digital Strategy RAG Assistant

Search selected passages from JPMorganChase's 2024 and 2025 annual reports by year and business scope. Each result includes the matching words, passage text, printed page number and a link to the relevant PDF page.

**Current implementation** — The keyword search covers seven reviewed passages across three pages. It supports one report year per query. Vector search, generated answers and automated comparisons across years are [planned](docs/PROJECT_PLAN.md).

## Why business scope matters

The 2025 report discusses Chase UK banking and personal investing on the same page. A search for customer numbers can pick up either business. The pilot labels each passage separately so a query for UK banking balances retrieves the bank's figures without mixing in investment assets.

| Query | Year | Scope | Result in the two-year sample |
| --- | --- | --- | --- |
| `customers balances` | 2025 | `Chase_UK` | `chase-uk-bank-metrics` · [PDF 57](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf#page=57), printed 55 |
| `LLM Suite` | 2024 | `group` | `group-llm-suite` · [PDF 62](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2024.pdf#page=62), printed 60 |
| `LLM Suite` | 2024 | `Chase_UK` | `[]` · the sample contains only group-level evidence for that rollout |

An empty result describes the limits of the selected sample. It cannot establish whether a business used a particular product.

## Run the search

Use Python 3.11 or later. Run these commands from the repository root in a macOS or Linux shell. The first run downloads two official PDFs. The search runs locally without a model, API key or database.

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

`--two-year` selects the larger sample. `--year` filters it to one report year. Omit `--scope` to search all business labels for that year. To reproduce the original six-passage sample, run `python scripts/prepare_pilot_chunks.py` and omit `--two-year` from the query.

## Verify the results

```bash
python -m unittest discover -s tests -v
```

The tests cover source references, business boundaries, footnote links, word matching and the original sample's behaviour after adding the 2024 passage. The optional [PDF extraction comparison](docs/DATA_PROCESSING.md#comparing-pdf-extractors) requires PyMuPDF. Its PDF integration tests skip when that dependency is missing.

## Technical documentation

| Guide | Use it to |
| --- | --- |
| [Source audit](docs/SOURCE_AUDIT.md) | Verify the PDF snapshot, reproduce the 736-page text audit and check printed page numbers. |
| [Data processing](docs/DATA_PROCESSING.md) | Trace a search result back to the source, inspect passage boundaries and compare PDF extractors. |
| [Retrieval examples](evaluation/phase1_retrieval_notes.md) | Inspect successful matches, a weak match and the effect of adding 2024 evidence. |
| [Project plan](docs/PROJECT_PLAN.md) | Review the proposed architecture, evaluation design and release criteria. |

## Sources and attribution

This independent project uses [official annual reports](data/source_manifest.json). The PDFs, extracted text and generated search files stay local. The repository includes the source references, annotations and code needed to reproduce the pilot.

The [arXiv RAG System](https://github.com/choeyunbeom/arxiv_rag_system) informed the planned retrieval experiments. The implementation here was written independently for banking disclosures.
