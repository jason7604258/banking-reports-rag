# Retrieval checks

These examples use the [development questions](dev_questions.json) against `phase2-pilot-v2`, a sample of seven reviewed passages. Each query runs twice, first with the report year alone and then with an exact business scope. The checks measure whether the expected source appears first. A held-out evaluation and generated answers are still planned.

## Where a keyword match falls short

**DEV-003** asks whether International Consumer Banking (ICB) initiatives are financially reported in Consumer & Community Banking (CCB) because they appear in the CCB letter.

With only the year selected, the platform paragraph on PDF page 57 ranks first. It shares three terms with the question, while the financial reporting footnote on page 59 shares only one. The footnote contains the decisive detail. It places international consumer initiatives in Corporate.

| Rank by year alone | Passage ID | Matched words | 2025 PDF page |
| --- | --- | --- | ---: |
| 1 | `icb-platform` | `ccb`, `icb`, `initiatives` | 57 |
| 2 | `ccb-icb-strategies` | `ccb`, `icb` | 57 |
| 3 | `icb-financial-reporting-note` | `initiatives` | 59 |

After [building the two-year sample](../README.md#run-the-search), reproduce both results from the repository root.

```bash
question="Does ICB's appearance in the CCB letter mean its initiatives are financially reported in CCB?"
python scripts/keyword_search.py "$question" --two-year --year 2025
python scripts/keyword_search.py "$question" --two-year --year 2025 --scope ICB_reporting
```

The second command returns only the [reporting footnote](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf#page=59). The caller supplies the label explicitly. The retriever does not infer it from the question. The [builder](../scripts/prepare_pilot_chunks.py) also links the platform passage to footnote 10 in the stored data.

## Three scoped examples

The [demo configuration](demo_priorities.json) records the expected first passage for each case. The tests read the question, year and scope from the development set and check the result against [reviewed page references](evidence_review.json).

| Case | What the year-only query retrieves | Scope | Expected first passage with that scope |
| --- | --- | --- | --- |
| DEV-001 · European expansion | The platform paragraph ranks first. The reporting footnote and investing passage also match. | `ICB` | `icb-platform` · PDF 57, printed 55 |
| DEV-002 · UK customers and balances | The UK passage ranks first. A Germany passage matches the singular word `customer`. | `Chase_UK` | `chase-uk-bank-metrics` · PDF 57, printed 55 |
| DEV-003 · Reporting treatment | The platform paragraph outranks the reporting footnote. | `ICB_reporting` | `icb-financial-reporting-note` · PDF 59, printed 57 |

Run the [two-year regression tests](../tests/test_two_year_sample.py) after downloading both PDFs.

```bash
python -m unittest discover -s tests -p 'test_two_year_sample.py' -v
```

## What adding a second year changed

| Case | Original six passages | Seven passages with `--two-year` |
| --- | --- | --- |
| DEV-006 · 2024 group rollout | No 2024 passages | `group-llm-suite` on PDF 62, printed 60 |
| DEV-002 · 2025 UK banking | `chase-uk-bank-metrics` first | Same first passage and page |
| `LLM Suite` · 2024, `Chase_UK` | No matches | No matches |

DEV-006 matches `2024`, `data`, `llm` and `suite`. The [2024 disclosure](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2024.pdf#page=62) describes a rollout to more than 200,000 colleagues worldwide and safeguards for customer and company data. It gives no UK-specific adoption count. With only one 2024 passage, this case tests coverage but cannot measure ranking among competing 2024 passages.

## Evaluation boundary

The builder reads the reports and source annotations independently of this directory. The tests load the development questions and expected results after building the samples. The ten questions include clarification, comparison and insufficient-evidence scenarios for later work. Only the implemented retrieval behaviour is tested here. See the [evaluation plan](../docs/PROJECT_PLAN.md#evaluation-design) for the proposed split and metrics.
