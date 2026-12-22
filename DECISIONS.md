# MaintainIQ decisions

These are implementation recommendations for Andrew to review. They were made in a single build pass. They do not represent personal interview answers, a peer review or twenty separate timed experiments.

## Priorities

A technician needs the correct machine, a source they can open and a clear stop when evidence is missing. A portfolio reviewer needs a short local setup, repeatable tests and measurements that distinguish a page hit from an answer. The estimates below use 1–5 ratings with weights of 35% for fit, 20% for local operation, 10% for learning time, 10% for role relevance, 15% for testability and 10% for reproducibility. The scores express engineering preferences. Only [measured results](evals/results.md) are benchmarks.

| Representative option | Fit | Local | Learn | Role | Test | Run | Weighted / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| SQLite + NumPy | 4 | 5 | 5 | 3 | 5 | 5 | 4.45 |
| Postgres + pgvector | 5 | 4 | 3 | 5 | 4 | 3 | 4.25 |
| Reviewed extraction | 4 | 5 | 5 | 4 | 5 | 5 | 4.55 |
| Local LLM selection | 3 | 4 | 3 | 5 | 3 | 3 | 3.40 |
| Custom harness | 5 | 5 | 4 | 4 | 5 | 5 | 4.80 |
| Hosted judge | 3 | 1 | 4 | 4 | 2 | 2 | 2.55 |

## D-001 · Answer layout

Use a structured envelope containing safety, manual evidence, history and trace. A paragraph is easy to write but makes warning order and individual citations difficult to enforce. A fixed text template would duplicate UI parsing in MCP clients. The browser uses the same envelope for refusals and prior traces. Revisit the layout after usability testing on a shop tablet.

## D-002 · Development environment

Use Python 3.12, uv and a checked-in lock, Ruff, mypy and pytest. A pip requirements file would be smaller but would need another process to pin transitive packages across platforms. The locked environment ran the fixture suite on macOS. Switch if the target organization already has a managed Python build system.

## D-003 · Database

Use SQLite for a single workstation with 500 orders. A read-only URI and query-only connections protect the catalog through the application. A separate writable review file keeps feedback independent of rebuilds. SQLite has no database roles. Postgres is preferable when concurrent writes, authentication or separate service accounts become necessary. DuckDB would be attractive for offline analysis.

## D-004 · Synthetic history

Use seeded event templates with varied shorthand and occasional failed actions. Clean templates understate logbook noise, and generated prose would require reviewing 500 individual repairs. The seed reproduces 42 weak-suction events on D-12 in 2026. The small vocabulary exaggerates regularity. Replace it with approved de-identified records before assessing field performance.

## D-005 · PDF parsing

Both PyMuPDF and pdfplumber found eight rows on G0844 PDF page 37 including the header. PyMuPDF provides text blocks, detected grids and page positions in one API. Multi-model tables still require explicit column rules. Check PyMuPDF licensing before distribution. Switch parsers or add OCR if scans or more challenging merged cells become necessary.

## D-006 · Chunk boundaries

Keep each numbered cause paired with the corresponding numbered remedy, with its symptom as section metadata. Preserve specification labels and values. General body blocks support direct search. Plain 120-word windows scored 78.2% hit@5 against 92.7% for structured hybrid retrieval. Add larger parent sections if testing shows a step needs more surrounding context.

## D-007 · Embeddings

Use quantized MiniLM through ONNX Runtime, attention-mask mean pooling and unit normalization. A larger sentence transformer would raise installation and memory costs. An embedding endpoint would move private documents off the workstation. Vector-only reached 94.5% hit@5. Compare a domain encoder when new terminology makes recall the primary failure.

## D-008 · Vector storage

Store float32 vectors with their source records and load a dense matrix at startup. At 2,212 vectors of 384 values, the matrix takes about 3.24 MiB. Exact scoring keeps the experiment reproducible. Qdrant and pgvector add a service but support larger indexes. Switch once memory or measured search time exceeds budget.

## D-009 · Keyword search

Use SQLite FTS5 with Porter stemming, quoted internal tokens and bound parameters. A Python BM25 index would duplicate persisted vocabulary. P0844075V3 has a regression test. Hyphens split tokens, so punctuation-only fault indicators require explicit interpretation. Add a normalized identifier column if more controllers introduce punctuation-sensitive codes.

## D-010 · Fusion

Combine up to 80 results per retriever by reciprocal rank with offset 20. A score blend needs calibration across incompatible scales. Hybrid alone scored below vector-only in this set. Keep keyword recall for literal part references and the hybrid path for comparison. Reassess on a held-out identifier set and compare vector plus the same reranker.

## D-011 · Reranking

Expand candidates using reviewed model-specific topic aliases, then prioritize exact topic, matching components and manufacturer row order. This moved hit@5 from 92.7% to 98.2%. Expansion and reranking are measured together, so the gain cannot be attributed to scoring alone. A cross-encoder may help when keeping aliases current becomes expensive.

## D-012 · Evaluation framework

Use a transparent Python harness and pipe-delimited cases. Ragas and DeepEval could add semantic grading, with calibration and additional model dependencies. The current harness can replay every named miss by row and measure retrieval separately. Add an external framework when the team has a validated semantic rubric.

## D-013 · Agent control

Use a bounded deterministic router with direct tool calls. An always-both baseline produced the same checklist result and 67.4% routing accuracy. The router avoids unnecessary calls. Unrestricted tool loops would introduce sequencing and termination risks. Consider a graph for multi-turn clarifications or more than three tools.

## D-014 · Generation

Default to direct extraction. Optional local Ollama models can select evidence IDs under a JSON schema. Both tested Llama sizes scored 77/92 against 88/92 for extraction. The larger selector exceeded its timeout six times. Extraction limits language coverage. Reconsider generation only with measured improvement and safety review.

## D-015 · Citation verification

Reconstruct a claim from its cited record and enforce identity, model and topic. Exact comparison catches a forged value. Similarity thresholds can accept near-identical passages with different numbers. The normal selector cannot write new prose, explaining the unchanged score when verification is disabled. Add entailment evaluation before allowing paraphrases.

## D-016 · Correctness

Require answer points, source anchors and matching refusal behavior. Exact full-string grading rejects harmless formatting changes. LLM grading needs independent labels. Case 89 shows a checklist can also be too narrow. Revisit the rubric with technicians before reporting a field quality claim.

## D-017 · API

FastAPI shares Python tool logic and provides validation and OpenAPI. Flask would require additional schema work. The HTTP tests cover invalid input, a full answer and persisted votes. Use streaming only if observed latency justifies incremental results while keeping safety first.

## D-018 · Interface

Serve semantic HTML, CSS and browser JavaScript from FastAPI. The application has three views and a detail page. A framework such as React would help on a larger collaborative frontend, while Streamlit would speed up prototyping. Chrome checks cover both 1200 and 390 pixel widths. Revisit when adding complex shared state.

## D-019 · Tracing

Use local JSON traces in SQLite and an Activity page. External tracing would simplify distributed correlation but add infrastructure and retention decisions. The feedback test verifies that a changed vote updates the rate. Add redaction, retention controls and OpenTelemetry before connecting real plants.

## D-020 · Hosting

Run a live loopback demo with optional Docker Compose. Public hosting on a managed service needs distribution rights for manuals, access controls for trace data and a compute budget. The browser works with no hosted inference. A public version should use an explicitly redistributable corpus or a separately approved demo dataset. No cloud resources were provisioned.
