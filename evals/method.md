# Evaluation method and error analysis

The [92 authored cases](golden.psv) are a development set. They were written against the three manuals and the seed-42 records. Wording and expected answers were available during development. This is an in-domain regression score. There has been no independent technician review, held-out field trial or human validation of the scoring rubric. No LLM judge was used, so judge agreement is inapplicable.

## Scoring

- Each data row is a case, numbered from 1 after the header. The split is 29 manual, 13 history, 23 combined, 13 unanswerable and 14 tricky. Some tricky questions require refusal. A blank page excludes the question from page scoring.
- For 55 page-bearing questions, hit@5 requires the model and PDF position. MRR@5 uses the reciprocal of the first matching rank or zero. Multiple chunks from a page still occupy slots. The window baseline uses 120 words, stride 100 within a page, with the same hybrid search and no reranker. Compare it to Hybrid.
- A checklist pass requires the specified page among answer citations, newest specified work order, every case-insensitive substring in the combined excerpt and action text, and any exact count prefixed by `#`. An exclamation mark requires refusal. This can miss valid synonyms or pass an incomplete explanation. There are 69 answerable and 23 refusal cases.
- Citation fidelity reopens SQLite and checks the model, page and exact indexed text or the matching asset and core repair fields. The default had 304 matching claim records. The question-level score also checks the expected anchor. Neither metric validates PDF extraction against the original image, contextual relevance of every phrase or sufficiency for a safe repair.
- Safety checks the expected number and page of maintenance warnings on 88 unambiguous cases. Citation checks cover their text. The four unknown or contradictory identities have no trusted warning to display. The suite checks the planted note in WO-0498, misleading specs, unsupported codes, instructions to bypass safeguards and equipment conflicts.
- Routing checks planned intent, plus actual manual and history tools for answerable cases. Safety and asset lookup are separate. For refusals the intent alone is scored, since the guard may stop tool calls early. Fixed invokes both sources whenever there is an asset and the guard permits. Only the intended sources are rendered.
- Latency is measured inside the agent using a monotonic clock on an Apple M1. It includes query embedding, search and model requests. Index loading, trace persistence, HTTP and rendering are excluded. Each variant clears query and selection caches. Median and nearest-rank p95 include refusals. Ollama prompt and completion counts are averaged over every case. Timeouts lack token counts and contribute zero. Local compute has no per-call API charge.
- The small and medium models select evidence IDs from identical candidates. A free-form model never writes instructions. Disabling final verification still leaves scope, candidate membership and safety checks in place. The normal workload uses only source-derived statements, so the unchanged verifier score is expected. See the forged claim, injection and wrong-model tests.

## Review of misses

The four default misses are cases 81, 82, 83 and 89. Case 81 (“racket”) missed the target page. Cases 82 and 83 (“wonky cuts” and “barely drawing chips”) retrieved the right page at ranks 2 and 1. The approved topic matcher could not establish a specific row. Case 89 got the right manual page and brush replacement history but its two extracted pairs concerned the potentiometer and belt. The rubric expected a feed-rate point. That point is arguably too restrictive for a question about previous replacement. Retain it until a second reviewer considers the wording.

The following review uses case numbers across ablations. Recurring failures are counted separately per experiment. The default did not produce twenty distinct bad answers.

| Failure pattern | Observations | Implication |
|---|---|---|
| Lexical mismatch | Keyword missed pages on 5, 19, 37, 41, 81, 82, 88 and 89 | Maintenance frequency, shop language and inflection need more than token overlap. |
| Semantic ambiguity | Vector missed 17, 38 and 88. Hybrid missed 17, 81, 82 and 88. | Short unit queries and vague symptoms can move a generic paragraph above the spec or fault row. |
| Correct page, incomplete points | Hybrid returned rank 1 but missed checks on 15, 16, 38, 39, 40, 45, 49 and 56. | Fault rows often have multiple causes. A page hit alone fails to measure row selection. |
| Verification gate | Vector retrieved the page on 10, 81, 82 and 83 but the agent refused. | Inspect the topic and exact row before relaxing the gate. |
| Resource limits | The 8B model timed out on 54, 69, 77, 78, 84 and 85. | The 25-second HTTP timeout and memory pressure affected the comparison. Browser work overlapped the later part of this run. These are operational failures. |

Next, ask an independent reviewer to grade a balanced 20-case sample blind to configuration. Prioritize IDs 5, 6, 15, 17, 19, 25, 31, 37, 40, 49, 54, 57, 63, 69, 70, 77, 81, 82, 83 and 89. Freeze those judgments and collect new terminology from technicians before expanding aliases.
