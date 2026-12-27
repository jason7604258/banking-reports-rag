# Keyword retrieval on the six reviewed passages

The search used the generated `phase2-pilot-v1` chunks. These checks use English questions from the development set. The retriever reads only `chunks.jsonl`. The query terms are lowercased, dotted initials such as U.K. are joined, and common English function words are dropped. Results are ordered by the number of distinct query words present in the passage. Ties preserve file order.

| Development question | Report year | First result with only a year filter | What the result shows |
| --- | --- | --- | --- |
| DEV-001 · Platform for International Consumer Banking's European expansion | 2025 | `icb-platform`, PDF 57, printed 55 | Five matching words put the expected passage first. The other hits were the reporting footnote on PDF 59 and the investing paragraph on PDF 57. Adding the ICB scope kept just the platform passage. |
| DEV-002 · Chase UK customer and balance figures | 2025 | `chase-uk-bank-metrics`, PDF 57, printed 55 | The words `chase` and `uk` matched. The Germany passage also appeared because it contains `customer`. Adding the Chase_UK scope removed it. Exact word matching treats singular and plural forms separately. |
| DEV-006 · LLM Suite rollout and data protection | 2024 | Empty list | This checks the pilot's coverage boundary. The source manifest includes the 2024 report, but the six searchable chunks all come from 2025. |

To reproduce, pass each full question from `evaluation/dev_questions.json` to `scripts/keyword_search.py` with the indicated `--year`. For the scoped results add `--scope ICB` or `--scope Chase_UK`. The passage IDs distinguish topics that share a PDF page. These development examples exercise the retrieval step. Held-out evaluation and generated answers remain pending.
