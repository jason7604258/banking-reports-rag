# Project plan

The goal is to answer English questions about digital banking, AI, technology and operational risk in JPMorganChase annual reports. A reader should be able to open the page supporting each material claim, identify the business it describes and check the period and unit of any figure.

## Current implementation

The [command-line pilot](../README.md#run-the-search) searches reviewed passages from the 2024 and 2025 reports. It returns source-linked text for a single year. The [data processing guide](DATA_PROCESSING.md) describes how the seven passages are built and ranked. Answer generation, a vector index, an API and a user interface are still planned.

## Questions that drive the design

| Question | Expected behaviour of the planned assistant |
| --- | --- |
| How did International Consumer Banking describe its expansion platform in 2025? | Cite the passage describing the platform and preserve its geographic scope. |
| How many customers does Chase have? | Clarify the year, market and customer measure before choosing a figure. |
| Does the group-wide LLM Suite rollout establish adoption by Chase UK? | Explain what the group disclosure supports and identify the missing UK evidence. |
| How did digital customer measures change between 2024 and 2025? | Retrieve each year separately and check the definitions before comparing figures. |
| What is today's Chase UK customer count? | State the date of the available evidence and explain why the report cannot supply a live count. |

### Scope and evidence rules

- Identify JPMorganChase group disclosures, US Consumer & Community Banking (CCB), International Consumer Banking (ICB) and Chase UK at passage level. ICB covers more than the UK. Retain mixed or unknown scope where necessary.
- Check the reporting footnote before attributing an international initiative to a financial segment. The letter containing the passage can discuss more than one business.
- Preserve the report year, metric period, unit and definition separately. Distinguish a future plan described in a report from an observed outcome.
- For comparisons, reserve retrieval capacity for each year. If only one year has evidence, cite it and state which year is missing. A change in wording alone cannot establish a change in performance.
- Keep evaluation answers outside all retrieval indexes. Treat a valid page link and a passage that supports a claim as separate checks.

## Proposed architecture

The first baseline will use dense retrieval and a single answer model. The diagram includes the later comparison branches so their effect on retrieval quality and latency can be measured separately.

```mermaid
flowchart TD
    A["Pinned annual reports"] --> B["Reviewed chunks and source metadata"]
    B --> C["Dense index"]
    B --> D["BM25 index"]
    Q["Question, reporting year and scope"] --> F["Retrieve per year and scope"]
    C --> F
    D --> F
    F -->|Dense baseline| G["Selected evidence"]
    F -->|Hybrid| H["Reciprocal rank fusion"]
    H --> G
    H --> I["Cross-encoder reranking"]
    I --> G
    G --> J["Generate answer with passage references"]
    J --> K["Check citations and scope"]
    K --> L["Answer and source cards"]
```

Candidate components include ChromaDB for vector search, Ollama for local model execution, FastAPI and Pydantic for the service, and Streamlit for the interface. Model selection depends on a benchmark of memory use, disk space and latency. The existing Python pilot runs without these services.

Each source card should show the report, business scope, PDF page, printed label when verified, a short supporting passage and an official link. The interface should report retrieval and generation times and surface missing evidence or failures.

## Evaluation design

The [ten initial development questions](../evaluation/dev_questions.json) cover source lookup, comparison, ambiguity and insufficient evidence. The [retrieval checks](../evaluation/README.md) cover three scoped examples and their expected sources. The [evidence review](../evaluation/evidence_review.json) records page references and anchors. No held-out scores are available.

The target is 20 development questions and 30 held-out questions. The proposed held-out set covers 10 single facts, 6 cross-year comparisons, 6 strategy summaries, 4 insufficient-evidence cases and 4 ambiguous questions. Keep paraphrases in the same split and freeze the test set before tuning. Version any subsequent changes to questions, evidence or answer keys and rerun all configurations.

Compare dense retrieval, dense plus BM25 with reciprocal rank fusion, and the same hybrid search with cross-encoder reranking. Hold the corpus, questions, embedding model, answer model, prompt, final evidence count and context budget constant. Record candidate counts, hardware and cold versus warm runs.

| Measure | Review method |
| --- | --- |
| Evidence coverage | Check whether the selected passages contain the required evidence. Score each year independently for comparisons. |
| Answer correctness | Check claims, business scope, numbers, units, definitions and periods against the source. |
| Citation validity and support | Verify the document and page, then check that the passage supports the associated claim. |
| Missing or ambiguous evidence | Track correct abstentions, incorrect refusals and clarification requests separately. |
| Performance and cost | Record retrieval, reranking and generation times, including median and slow cases. Record local resources or paid API usage where applicable. |

Publish the number of cases behind each result and representative failures. Select the default configuration using measured quality and latency.

## Delivery milestones

| Phase | Completion criterion | State |
| --- | --- | --- |
| 1. Sources | Pin both PDFs, verify evidence references and draft ten questions. | [Complete](SOURCE_AUDIT.md) |
| 2. Document processing | Check layout repairs on multiple pages, expand reviewed coverage and preserve traceable chunk IDs. | [In progress](DATA_PROCESSING.md) |
| 3. Baseline | Retrieve by year and scope, answer with citations and support single-year and comparison queries. | Planned |
| 4. Evaluation | Freeze the split, verify answer keys and reproduce baseline results. | Planned |
| 5. Retrieval experiments | Compare all three configurations and document accuracy and latency trade-offs. | Planned |
| 6. Application | Add an API, source cards, error handling, automated checks and reproducible deployment. | Planned |
| 7. Release | Verify a clean installation, publish results and failure cases, and record a short demonstration. | Planned |

The initial release focuses on narrative disclosures. Complex table calculations, live data, investment recommendations, multi-bank ranking and model fine-tuning are outside its scope.

The [arXiv RAG System](https://github.com/choeyunbeom/arxiv_rag_system) and its [retrieval experiments](https://github.com/choeyunbeom/arxiv_rag_system/blob/main/docs/retrieval_optimisation.md) informed the architecture. This project adds report-year filters, business-level evidence checks and separate comparison paths for each year.
