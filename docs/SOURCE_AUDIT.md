# Source audit

The [source manifest](../data/source_manifest.json) identifies the exact JPMorgan Chase & Co. annual reports used for the pilot. The audit found extractable text on all 736 pages. The current search uses reviewed excerpts from three of those pages.

| Report year | Official PDF | Pages with text | SHA-256 prefix |
| --- | --- | ---: | --- |
| 2024 | [Annual report](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2024.pdf) | 372 / 372 | `78443e60b318` |
| 2025 | [Annual report](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf) | 364 / 364 | `2a3ee9733eaf` |

The manifest records the full SHA-256 hash, byte count, page count, official URL, retrieval time and local path for each report. A report year identifies a filing period. A metric within it can refer to a different period. The PDF publication dates remain null because they have not been verified independently.

The official [2024 CEO letter](https://www.jpmorganchase.com/ir/annual-report/2024/ar-ceo-letters) and [2024](https://www.jpmorganchase.com/ir/annual-report/2024/ar-ceo-letter-marianne-lake) and [2025](https://www.jpmorganchase.com/ir/annual-report/2025/ar-ceo-letter-marianne-lake) business letters provide an HTML cross-check. The pilot uses the PDFs as its sole source to avoid counting the same disclosure twice.

## Reproduce the audit

Follow the [setup instructions](../README.md#run-the-search) first. With both PDFs present, run these commands from the repository root.

```bash
python scripts/prepare_sources.py
python scripts/verify_phase1.py
python scripts/audit_sources.py
python scripts/extract_page_samples.py
```

1. **Check the files.** Without `--download`, preparation stops if a PDF is missing. With the flag, it downloads missing files only. A hash mismatch stops preparation. Review any replacement PDF against the annotations before changing the manifest.
2. **Verify evidence references.** The verifier checks two document hashes and page counts, eight [evidence records](../evaluation/evidence_review.json) and ten [development questions](../evaluation/dev_questions.json). It checks that text anchors occur on the stated pages. Printed labels require visual review.
3. **Extract page text.** The audit writes `pages.jsonl`, `keyword_hits.json` and `extraction_audit.json` to `data/processed/`. Each line of `pages.jsonl` contains one page. Topic matches identify candidates for inspection.
4. **Repeat two extractions.** The sample script compares the source fields and exact text for 2024 PDF page 62 and 2025 PDF page 57 against the full export. Both matched, including whitespace (4,772 and 5,349 characters respectively). It saves the two records in `page_samples.jsonl`.

Repeatability alone cannot detect a heading inserted into a sentence on both runs. The [page 54 comparison](DATA_PROCESSING.md#comparing-pdf-extractors) shows why visual checks still matter.

## Checked page references

`pdf_page_index` starts at zero in Python. `pdf_page_number` starts at one for links and PDF viewers. `printed_page_label` records the number visible on the page. The raw export leaves this field empty. The table lists the labels checked against the rendered reports.

| Year | PDF page | Printed page | Evidence checked | In search sample |
| --- | ---: | ---: | --- | --- |
| 2024 | 62 | 60 | Group LLM Suite rollout and data protection | Two-year sample only |
| 2024 | 65 | 63 | Consumer banking customer metrics and strategy | No |
| 2024 | 69 | 67 | Data, cloud and AI capabilities | No |
| 2025 | 54 | 52 | Digital engagement, reading order and repeated chart labels | No |
| 2025 | 57 | 55 | International Consumer Banking, Chase UK and investing | Both samples |
| 2025 | 59 | 57 | AI disclosures and the financial reporting note | Footnote 10 in both samples |

For example, the 2025 UK banking passage is on page index 56, opens at PDF page 57 and shows 55 in print. Only reviewed labels are attached to [searchable passages](DATA_PROCESSING.md). Do not infer a fixed offset across reports.

## Local files

Git excludes `data/raw/`, `data/processed/` and `artifacts/`. The optional `python scripts/check_environment.py` command records local runtime details in `docs/environment_check.json`. This machine-specific snapshot also stays outside version control.
