# Data processing and retrieval

The pilot turns reviewed excerpts from two annual reports into searchable JSON Lines files. The [source audit](SOURCE_AUDIT.md) covers every PDF page. The search corpus is deliberately smaller so that each result can be traced to a specific business, page and passage.

## Build both samples

Complete the [setup](../README.md#run-the-search) first. Run the following commands from the repository root.

```bash
python scripts/prepare_pilot_chunks.py
python scripts/prepare_pilot_chunks.py --two-year
```

| Build | Input pages | Passages | Output under `data/processed/` |
| --- | --- | ---: | --- |
| `phase2-pilot-v1` | 2025 PDF 57 and 59 | 6 | `phase2_pilot/` |
| `phase2-pilot-v2` | Same pages plus 2024 PDF 62 | 7 | `phase2_two_year/` |

Both builds read the pinned PDFs directly. The [base annotations](../data/pilot_passage_annotations.json) define six passages. The [additional annotations](../data/two_year_additions.json) add one passage and two word repairs specific to that passage. The two builds write to separate directories. Development questions and expected answers stay outside ingestion.

## Trace a result to the report

A search for UK banking figures returns `chase-uk-bank-metrics`. The adjacent investing paragraph reports a different customer count and a different asset measure. Tagging the entire page as UK banking would allow both passages through the same filter.

| Passage ID | Year | PDF / print | Exact `entity_scope` | Evidence |
| --- | --- | --- | --- | --- |
| `icb-platform` | 2025 | 57 / 55 | `ICB` | European expansion platform and a link to footnote 10 |
| `ccb-icb-strategies` | 2025 | 57 / 55 | `mixed` | Distinct strategies for US and international consumer banking |
| `chase-uk-bank-metrics` | 2025 | 57 / 55 | `Chase_UK` | UK banking customers and balances |
| `personal-investing` | 2025 | 57 / 55 | `JPM_Personal_Investing` | Investing customers and client investment assets |
| `icb-germany-plan` | 2025 | 57 / 55 | `ICB` | A prospective launch in Germany |
| `icb-financial-reporting-note` | 2025 | 59 / 57 | `ICB_reporting` | Financial reporting treatment of international consumer initiatives |
| `group-llm-suite` | 2024 | 62 / 60 | `group` | Group rollout and data protection |

The [builder](../scripts/prepare_pilot_chunks.py) records four files per sample.

| File | How to inspect a result |
| --- | --- |
| `chunks.jsonl` | Locate the returned `chunk_id`. Read `passage_id`, `chunk_text`, scope, source URL, page references and linked IDs. |
| `passages.jsonl` | Look up that `passage_id`. Compare `source_excerpt` with `clean_text` and inspect `applied_repairs`. |
| `raw_pages.jsonl` | Match `document_id` and `pdf_page_number`. Slice `raw_text[source_char_start:source_char_end]` with offsets from the passage. |
| `summary.json` | Inspect the corpus version, annotation hashes, passage counts, scopes and split settings. |

### Boundaries and cleaning

The builder verifies each PDF hash before extracting text with pypdf. Each start and end anchor must match exactly once on its page. Overlapping passages and missing scope anchors fail the build.

The cleaner applies Unicode NFKC normalisation, collapses whitespace and applies the listed repairs. For example, a line break can leave `prod - uct` after whitespace normalisation. A reviewed rule joins it as `product`. Genuine compounds such as `cloud-native` retain their hyphen. The original excerpt remains available for inspection.

Source offsets count Unicode code points in the raw page text. Chunk offsets refer to the cleaned passage. Both use an exclusive end position. A chunk can therefore point to a shorter span within a passage while retaining the full passage's source offsets.

### Splitting and footnotes

The default limit is 180 whitespace-delimited words with 30 words of overlap. The seven reviewed passages fit in one chunk each. The [split tests](../tests/test_pilot_chunks.py) exercise longer inputs. Model token counts will depend on the eventual tokenizer.

Chunk IDs include the corpus version, document hash, PDF page, passage ID, split index and text. Use `passage_id` to compare the same reviewed passage across versions. The builder resolves footnotes by document, letter and footnote number, then rebuilds links for each corpus version. This connects the platform paragraph on PDF 57 to footnote 10 on PDF 59 without picking up a different letter's footnote 10.

## How ranking works

```bash
python scripts/filter_chunks.py --year 2024 --scope group --two-year
python scripts/keyword_search.py "LLM Suite" --year 2024 --two-year
```

The [filter](../scripts/filter_chunks.py) selects the report year. When the query includes `--scope`, it also requires an exact match on the business label. The [search function](../scripts/keyword_search.py) lowercases English terms, joins dotted initials such as `U.K.` and removes common words. It ranks eligible chunks by the number of distinct query terms in `chunk_text`. Chunks with no shared terms drop out. Ties retain file order.

The 2024 query above returns `group-llm-suite` with `llm` and `suite` as matched words. The original sample returns an empty list for that year. There is only one 2024 passage, so this example tests coverage. See the [retrieval checks](../evaluation/phase1_retrieval_notes.md) for a 2025 query with competing passages.

## Comparing PDF extractors

The layout experiment uses [2025 PDF page 54](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf#page=54) (printed 52). This page is outside both search samples.

```bash
python -m pip install -r requirements-compare.txt
python scripts/compare_page_54.py
python -m unittest discover -s tests -p 'test_compare_page_54.py' -v
```

The [comparison script](../scripts/compare_page_54.py) saves both raw text files and `2025-p54-metrics.json` under `artifacts/reviews/`. The table describes default text extraction before any coordinate-based grouping.

| Check | pypdf 6.10.0 | PyMuPDF 1.28.2 |
| --- | ---: | ---: |
| Extracted characters, including whitespace | 3,449 | 2,618 |
| Occurrences of the single `+4% CAGR` label | 6 | 1 |
| Occurrences of the joined year string `202520242019` | 36 | 0 |
| Heading interrupts the sentence across columns | Yes | Yes |
| `digital engagement` appears as an unbroken phrase | No | No |
| Growth rates still paired with the correct totals | Yes | Yes |

Both outputs preserve 3% with 94 million customer relationships and 5% with 75 million for digital engagement. PyMuPDF reduces duplicate chart labels on this page, but the phrase still contains a soft hyphen and a line break. The order of year labels also needs checking.

A separate check groups PyMuPDF text blocks by the six chart positions on this page. The [regression test](../tests/test_compare_page_54.py) compares each business and its compound annual growth rate against the rendered chart. For example, Business Banking maps to +8% and Credit Card to +7%. These coordinates depend on this layout. The main builder continues to use pypdf while other layouts are evaluated.
