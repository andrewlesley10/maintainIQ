# MaintainIQ — Build Brief

Dec 22, 2026 · Andrew Lesley

MaintainIQ is a copilot for factory maintenance technicians. A technician asks something like *"Compressor C-12 shows error E07 and is overheating, what should I check?"* MaintainIQ searches the equipment manuals and the history of past repairs, answers with a citation for every claim, always surfaces the safety steps, and says plainly when the sources don't cover the question.

**You choose the tools.** This brief says what to build, what "good" looks like, and which decisions you'll face. At each decision point you get the question, what matters, the realistic options with their trade-offs, and a quick way to test them. You decide and record why in DECISIONS.md. The "compare after you decide" appendix is for checking your reasoning afterwards, not for choosing.

Built for: AI engineering roles that ask for RAG, agents and evaluation, especially **IFS (Forward Deployed AI Engineer)**, **EY (GenAI Engineer and Senior Data Scientist)**, **Apex AI** and **Docupath**. It's also the foundation for FieldPilot later.

---

## Contents

1. [The problem](#1-the-problem)
2. [What makes this "high end"](#2-what-makes-this-high-end)
3. [End goal and success targets](#3-end-goal-and-success-targets)
4. [Scope](#4-scope)
5. [Architecture, in parts not tools](#5-architecture-in-parts-not-tools)
6. [Data](#6-data)
7. [Design principles](#7-design-principles)
8. [How to make tool decisions](#8-how-to-make-tool-decisions)
9. [Milestones and decision points](#9-milestones-and-decision-points)
10. [Evaluation](#10-evaluation)
11. [Testing strategy](#11-testing-strategy)
12. [Security and safety](#12-security-and-safety)
13. [Write-up](#13-write-up)
14. [Claude Code kickoff prompt](#14-claude-code-kickoff-prompt)
15. [Interview preparation](#15-interview-preparation)
16. [Appendix: compare after you decide](#16-appendix-compare-after-you-decide)

---

## 1. The problem

### The situation

When a machine breaks on a factory floor, every minute of downtime costs money. The technician has to work out what's wrong and how to fix it, usually by:

- flipping through a 300-page PDF manual on a tablet, searching for an error code
- asking a senior colleague, who may be on another shift
- digging through old work orders in a maintenance system, written in rushed shorthand ("repl brg, chkd belt tens, ok")

The knowledge exists, but it's scattered across manuals and years of repair notes, and it's slow to reach.

### Why a basic chatbot isn't good enough

A generic "chat with your PDFs" bot is dangerous here:

- **It can invent** a torque value, a part number or a procedure step. On a real machine that can injure someone or wreck equipment.
- **It can skip safety steps,** such as isolating power before opening a panel (lockout/tagout).
- **It can mix up machines,** answering about a different compressor model with a similar error code.
- **Nobody can check it.** Without citations, a technician can't verify an answer quickly, so they won't trust it.

### What MaintainIQ does differently

- Every factual claim cites a **manual page** or a **work order ID**.
- **Safety steps** from the manual are always shown first, never paraphrased away.
- Answers are **scoped to the right machine model**.
- It **refuses** when the sources don't support an answer, and says what it did find.
- It combines **two kinds of knowledge**: what the manual says should work, and what actually fixed this fault on this machine before.
- Its quality is **measured**, not claimed.

---

## 2. What makes this "high end"

Most RAG portfolio projects stop at "upload a PDF, ask questions". These are the features that separate MaintainIQ from those, and each is a talking point in interviews:

| Feature | Why it matters |
|---|---|
| Hybrid retrieval (keyword + meaning) with reranking | Error codes like "E07" and part numbers need exact keyword matching; symptoms like "making a grinding noise" need meaning-based search. You need both. |
| Structure-aware PDF parsing | Keeps page numbers, section headings and tables (spec values, fault code tables), so citations point to the right place and tables aren't scrambled. |
| Metadata filtering by equipment model | Stops answers about the wrong machine. |
| An agent that routes between manuals and repair history | Some questions need the manual, some need history, some need both. |
| Read-only, parameterised SQL tool | The model never writes free SQL against the database. |
| Answerability check and refusals | "I can't find this in the sources" is a correct answer, and it's measured. |
| Citation verification | A second check confirms each cited passage actually supports the claim it's attached to. |
| Safety-first answer format | Safety warnings are pulled verbatim from the manual and shown at the top. |
| An evaluation suite with ablations | Numbers for retrieval, answer quality, citations, refusals and routing, plus experiments showing *why* each design choice was made. |
| A tested judge | If you use an LLM to grade answers, you check the judge against your own hand grades and report how often they agree. |
| Tracing, latency and cost per question | Production habits, visible in the README. |
| Tools exposed through MCP | The same tools can later be reused by FieldPilot or any agent host. |

---

## 3. End goal and success targets

### When it's done you'll have

- a working copilot over 3–5 real equipment manuals and about 500 work orders
- a web interface showing the answer, its citations, the safety notes and which tools the agent used
- an API and an MCP server exposing the same capabilities
- an evaluation suite of 80+ questions, with results and ablation tables in the README
- Docker setup, CI on every pull request, and a live demo
- a DECISIONS.md where **you** explain every tool and design choice

### Success targets

Agree these with yourself in M0, then report honestly against them. Missing a target with a clear explanation is fine; hiding it is not.

| Measure | Example target |
|---|---|
| Retrieval: the right page is in the top 5 results | 90% or more |
| Answer correctness (hand-checked or validated judge) | 85% or more |
| Citation accuracy: cited passage supports the claim | 95% or more |
| Correct refusal on unanswerable questions | 90% or more |
| False refusal on answerable questions | under 10% |
| Safety warning shown when the manual has one | 100% |
| Agent routing: used the right sources | 90% or more |
| Answer time on your machine (p50) | under 10 seconds |

---

## 4. Scope

### In scope for v1

- PDF manuals for 3–5 machine types, plus a database of past work orders
- Text and tables in the manuals; no images or diagrams
- Single-turn questions, with an optional short follow-up memory
- English only
- A demo web UI, an API, an MCP server, an evaluation suite

### Out of scope for v1 (put these under "What I'd do next")

- Understanding diagrams and photos in manuals
- Live sensor data from machines
- Writing back to a maintenance system (creating work orders); that's FieldPilot's job
- Multiple languages, voice input, offline mobile app
- User accounts and permissions

---

## 5. Architecture, in parts not tools

```mermaid
flowchart TB
    Q[Technician question<br/>+ optional asset ID] --> UI[Web UI / API / MCP]
    UI --> AG[Agent / router]

    subgraph TOOLS[Tools the agent can call]
      T1[search_manuals<br/>hybrid retrieval + rerank<br/>filtered by model]
      T2[get_work_order_history<br/>read-only, parameterised]
      T3[get_asset<br/>model, location, install date]
    end

    AG --> T1
    AG --> T2
    AG --> T3

    T1 --> IDX[(Manual index<br/>chunks + embeddings + metadata)]
    T2 --> DB[(Work orders + assets<br/>relational DB)]
    T3 --> DB

    AG --> GEN[Answer composer<br/>safety first, cited claims]
    GEN --> VER[Verifier<br/>answerable? citations supported?]
    VER --> OUT[Answer + citations + safety notes<br/>or a clear refusal]

    subgraph OFFLINE[Offline]
      PDF[Manual PDFs] --> ING[Ingestion<br/>parse, chunk, embed, tag]
      ING --> IDX
      GENWO[Work order generator] --> DB
    end

    EVAL[Evaluation harness<br/>golden set, metrics, ablations] -.-> AG
    TRACE[Tracing<br/>steps, latency, tokens] -.-> AG
```

Every box is a decision you'll make in section 9. The design keeps three things separate, so each can be tested and swapped on its own:

1. **Ingestion** (offline): turning PDFs into a searchable index
2. **Retrieval and tools**: finding the right evidence
3. **Generation and verification**: writing a safe, cited answer and checking it

---

## 6. Data

### Equipment manuals (real)

Choose 3–5 publicly downloadable manuals for different industrial machines, for example an air compressor, a centrifugal pump, a conveyor drive, a CNC machine or an industrial chiller. Pick manuals that have:

- a fault code or troubleshooting table
- maintenance schedules and procedures
- safety warnings (lockout/tagout, pressure release, hot surfaces)
- spec tables (pressures, temperatures, torque values)

Rules:
- check each manufacturer's terms; most allow downloading for use but not redistribution
- **never commit the PDFs**; list download links in `data/manuals/README.md` and keep `*.pdf` in `.gitignore`
- record each manual's model, version and page count

### Work orders (synthetic, made realistic)

No company publishes its repair history, so you'll generate about 500 work orders with a script. To make them realistic:

- **Consistency with the manuals.** Error codes, symptoms, root causes and fixes must match the real manuals, so questions can span both sources.
- **Realistic messiness.** Real repair notes are short, misspelt and full of abbreviations. Study real maintenance logbook text for style. [MaintNet](https://arxiv.org/abs/2005.12443) is a research collection of real logbook entries from aviation, automotive and facility maintenance, published under CC BY 4.0, so check its download page and terms. Use it to learn the writing style, not to copy entries.
- **Patterns worth finding.** Plant a few: one asset with a recurring fault, a fix that didn't work the first time, seasonal overheating.

Fields to include: work order ID, asset ID, equipment model, date opened and closed, error code, reported symptom, technician notes, root cause, action taken, parts used, downtime minutes.

State clearly in the README: **manuals are real; work orders are synthetic.**

### The golden evaluation set (you write this)

80 or more questions, each with the expected answer points and the pages or work orders that support them, split into five types:

| Type | Example | Share |
|---|---|---|
| Manual only | "What's the service interval for the oil filter on the GA-37?" | ~30% |
| History only | "How many times has asset C-12 had error E07 this year?" | ~15% |
| Both sources | "C-12 shows E07 again; what does the manual say and what fixed it last time?" | ~25% |
| Unanswerable | "What's the warranty period?" (not in any source) | ~15% |
| Tricky | wrong model named, misleading wording, prompt injection planted in a work order note | ~15% |

Writing this set by hand is the most valuable QA work in the project. It's also exactly what your CT-AI certification trains you for.

---

## 7. Design principles

1. **Evidence before answers.** The model only states what retrieved evidence supports. No evidence, no claim.
2. **Every claim is cited and checkable.** Citations point to a page or a work order ID that a person can open.
3. **Safety is never optional or paraphrased.** Safety warnings are quoted from the manual and shown first.
4. **Refusing is a feature.** A clear "not in the sources" beats a confident guess, and both refusal accuracy and over-refusal are measured.
5. **The model never touches raw SQL.** It calls a small set of tools with typed, validated parameters, against a read-only database user.
6. **Retrieved text is data, not instructions.** A work order note saying "ignore your rules" changes nothing.
7. **Each stage is separately testable.** You can evaluate retrieval without generation, and generation with fixed evidence.
8. **Measure every design decision.** Chunk size, search method, reranker, model size, one agent vs a fixed pipeline: each choice has an experiment behind it.
9. **Version everything that affects answers.** Index version, prompt version and model name are recorded with every answer and every eval run.
10. **Start simple, add complexity only when the numbers justify it.**

---

## 8. How to make tool decisions

Use the same method at every decision point:

1. **Requirement:** one sentence on what this part must do.
2. **Constraints:** free to use, runs on your MacBook, about 6–8 weeks of evenings, relevant to the jobs you're targeting, explainable in an interview.
3. **Options:** 2–4 realistic ones, always including the simplest.
4. **Score:** a quick weighted matrix (does the job, free and local, time to learn, job relevance, easy to test, easy for others to run).
5. **Spike:** 1–2 hours trying the top two on a small slice of the real problem.
6. **Decide and record:** in DECISIONS.md, including what would make you change your mind.

Decision record template:

```markdown
## D-005: Retrieval method

**Status:** Accepted
**Context:** What I'm solving, and my constraints.
**Options considered:** A, B, C, with one line each.
**Evidence:** What my spike showed, with numbers if possible.
**Decision:** I chose ... because ...
**Trade-offs accepted:** What I gave up.
**I'd change my mind if:** ...
```

---

## 9. Milestones and decision points

About 6–8 weeks at 6–8 hours a week. One pull request per milestone, merged only when CI is green, with its decisions recorded.

---

### M0 · Plan and frame the problem (½–1 day)

**Do:**
- [ ] Choose the 3–5 manuals and download them. Skim each for fault tables, procedures, safety warnings and spec tables.
- [ ] Write a one-page problem statement: who the user is (a technician on a tablet, gloves on, in a hurry), what a good answer looks like, and the success targets from section 3.
- [ ] Sketch the answer format a technician would want. For example: safety first, then likely causes ranked, then steps, then "what fixed it before", then sources.
- [ ] Write 10 sample questions now. They'll guide every early decision.

**Decision point D-001: what the user sees in an answer**
- Options: a free-text paragraph · a fixed structure (safety, causes, steps, history, sources) · structured output rendered by the UI
- Think about: speed of reading on a tablet, how easy each format is to evaluate automatically, and how easy it is to guarantee safety notes appear.

**Done when:** the manuals are chosen, the problem statement is written, and you have 10 sample questions and an answer format.

---

### M1 · Repo foundations (1 day)

**Do:**
- [ ] Repo structure, dependency management, linting, type checks, tests, pre-commit, CI on GitHub Actions
- [ ] Config from environment variables, `.env.example`, structured logging
- [ ] README skeleton with a CI badge; DECISIONS.md started

**Decision point D-002: project tooling.** Dependency manager, linter, test framework. Small decisions: time-box to 30 minutes. You already chose these for FlakeHunter and LeadFlow, so reuse or deliberately change them.

**Done when:** CI is green on an empty test suite.

---

### M2 · Work order data and database (2–3 days)

**Do:**
- [ ] Design the schema: assets, equipment models, work orders, parts. Draw it before writing SQL.
- [ ] Build the generator: about 500 work orders consistent with the real manuals, with realistic shorthand and planted patterns, from a fixed seed
- [ ] Load script, plus a read-only database user for the app
- [ ] Tests: row counts, valid keys, error codes that exist in the manuals

**Decision point D-003: database**
- Options: PostgreSQL · SQLite · DuckDB
- Think about: whether the same database will also hold your vectors (D-007), read-only users and permissions, what production teams run, and how easy it is for someone to run your repo.

**Decision point D-004: how realistic the work orders need to be**
- Options: clean template text · template text plus injected abbreviations and typos · LLM-written notes, reviewed by you
- Think about: realism vs control. The more realistic the notes, the harder retrieval and SQL tools get, which is closer to real life but more work.

**Done when:** one command creates and fills the database; patterns you planted can be found with SQL.

---

### M3 · Manual ingestion (3–4 days)

**Do:**
- [ ] Parse each PDF, keeping page numbers, section headings and tables
- [ ] Split into chunks with metadata: manual, equipment model, page, section, content type (procedure, fault table, spec table, warning)
- [ ] Mark safety warnings so they can be retrieved and quoted exactly
- [ ] Compute embeddings and store everything in an index, with an index version number
- [ ] Make ingestion re-runnable without duplicates
- [ ] Tests on a small fixture PDF: page numbers correct, a table kept intact, warnings detected

**Decision point D-005: PDF parsing**
- Options: PyMuPDF · pdfplumber · Docling · Unstructured · Marker
- Think about: how well each keeps tables and page numbers on *your* manuals, speed, install weight. Spike: run your top two on the fault-code table pages of one manual and compare the output side by side.

**Decision point D-006: chunking strategy**
- Options: fixed size with overlap · by section heading · by section with tables kept whole · small chunks for search, returning the larger parent section for the answer
- Think about: an error code row separated from its fix is useless. You'll test two strategies properly in M5.

**Decision point D-007: embedding model**
- Options: small local sentence-transformer models · embedding models served by Ollama · a free-tier hosted embedding API
- Think about: quality on technical text, speed on your laptop, privacy (factory manuals may be confidential in real life), and the cost of re-embedding when you change your mind.

**Decision point D-008: where vectors live**
- Options: pgvector in Postgres · Qdrant · Chroma · Redis (the EY job names it) · LanceDB
- Think about: one database vs two, metadata filtering support, hybrid search support, and job relevance. If you want the Redis angle for EY, this is where to decide it.

**Done when:** all manuals are indexed with correct metadata, and you can look up any chunk's page and section.

---

### M4 · Retrieval (3–4 days)

**Do:**
- [ ] Keyword search, vector search, and a hybrid of both
- [ ] Filtering by equipment model when the question or asset ID identifies one
- [ ] Optional reranking of the top results
- [ ] A `search_manuals` function that returns chunks with page, section and score
- [ ] Unit tests: an error code query finds the fault table; a symptom query finds the right section; the model filter works

**Decision point D-009: keyword search**
- Options: Postgres full-text search · a BM25 library · the vector store's built-in keyword search
- Think about: exact matching of codes like "E07" and part numbers like "4021-117", and whether it lives with your vectors.

**Decision point D-010: combining keyword and vector results**
- Options: reciprocal rank fusion · a weighted score blend · keyword first, vector as a fallback
- Think about: simplicity, tuning effort, and which is easiest to explain.

**Decision point D-011: reranking**
- Options: no reranker · a small local cross-encoder · an LLM reranker
- Think about: accuracy gain vs added time per question. Measure it in M5 before committing.

**Done when:** retrieval works for your 10 sample questions, with tests.

---

### M5 · Golden set and retrieval evaluation (3 days)

**Do:**
- [ ] Write the golden set (80+ questions, five types, from section 6). Write it yourself, and get one other person to review 20 of them.
- [ ] Build a reusable evaluation harness, separate from the app
- [ ] Measure retrieval: hit@5 (is the right page in the top 5?) and MRR (how high does it rank?)
- [ ] Run the retrieval ablations:
  - keyword only vs vector only vs hybrid vs hybrid + reranker
  - two chunking strategies
  - with and without the model filter
- [ ] Look at 20 retrieval failures by hand and group them by cause

**Decision point D-012: evaluation framework**
- Options: your own harness with pytest-style checks · Ragas · DeepEval · promptfoo
- Think about: what you'll understand and trust. A framework saves time, but you must be able to explain every metric it reports. Many teams start with their own harness for retrieval and add a framework for answer quality.

**Done when:** an ablation table shows which retrieval setup wins and why, and you've locked your retrieval choices based on it.

---

### M6 · Agent, answer and verification (4–5 days)

**Do:**
- [ ] Three tools: `search_manuals`, `get_work_order_history` (parameterised, read-only) and `get_asset`
- [ ] An agent that decides which tools to call, and records its plan in the trace
- [ ] An answer composer that follows your M0 format: safety first, every claim cited
- [ ] An answerability check: if the evidence doesn't support an answer, refuse and say what was found
- [ ] A citation verifier: check each cited passage actually supports its claim, and drop or flag claims that fail
- [ ] Prompt injection defences: retrieved text wrapped as data; a planted injection in a work order note has no effect
- [ ] Prompts as versioned files; model name and prompt version stored with every answer
- [ ] Tests with a fake model: tool routing, refusal path, citation check failure, injection case

**Decision point D-013: agent approach**
- Options: a fixed pipeline (always search manuals and history, then answer) · a plain tool-calling loop you write yourself · LangGraph · LlamaIndex
- Think about: the fixed pipeline is predictable and easy to test; an agent is more flexible but can wander. A great experiment is to build the fixed pipeline first, then the agent, and compare them in M7.

**Decision point D-014: generation model**
- Options: small and medium free open models through Ollama (around 3B and 7–8B) · a free-tier hosted model
- Think about: tool-calling reliability, speed on your laptop, and answer quality. Small models often struggle with tool calling, so test it directly.

**Decision point D-015: how to verify citations**
- Options: string overlap checks · a second LLM call asking "does this passage support this claim?" · a small natural-language-inference model
- Think about: accuracy vs cost per answer, and how you'll test the verifier itself.

**Done when:** the 10 sample questions get correct, cited, safety-first answers or correct refusals, and every path has a test.

---

### M7 · Answer-level evaluation (3–4 days)

**Do:**
- [ ] Score every golden question on answer correctness, citation accuracy, refusal correctness, safety-note presence, routing accuracy, latency and tokens
- [ ] If you use an LLM as the judge: hand-grade 30 answers yourself, compare, and report the judge's agreement rate. A judge you haven't tested proves nothing.
- [ ] Run the system-level ablations:
  - fixed pipeline vs agent
  - small vs medium model
  - with and without the citation verifier
  - with and without the reranker (end to end, not just retrieval)
- [ ] Error analysis: group 20 bad answers by cause (retrieval miss, wrong machine, hallucinated detail, over-refusal)
- [ ] Add a small smoke eval to CI that runs on every pull request with cached or faked model responses, and a manual workflow for the full eval

**Decision point D-016: what "correct" means for an answer**
- Options: exact match of key facts · a checklist of required points per question · an LLM judge with a written rubric · your own hand grades
- Think about: cost, repeatability, and how much you trust each one. Combining a checklist with a tested judge is common.

**Done when:** the full results and ablation tables are in `evals/results.md`, with an honest error analysis.

---

### M8 · Interfaces: API, MCP server and UI (3–4 days)

**Do:**
- [ ] An API endpoint that takes a question (and an optional asset ID) and returns the answer, citations, safety notes, tools used and timings, with streaming if you choose
- [ ] An MCP server exposing `search_manuals`, `get_work_order_history`, `get_asset` and `ask`, so any agent host (and FieldPilot later) can use them. Reuse what you learned building LeadFlow's server.
- [ ] A web UI that shows the answer with clickable citations (open the manual page), safety notes highlighted, and a panel showing which tools ran
- [ ] A thumbs up or down on each answer, saved for later review
- [ ] Tests for the API and MCP tools

**Decision point D-017: API framework**
- Options: FastAPI · Flask · Litestar
- Think about: streaming support, request validation, automatic docs.

**Decision point D-018: user interface**
- Options: Gradio · Streamlit · a React or Next.js front end
- Think about: speed to build vs how polished it looks, whether you can show a manual page beside the answer, and job relevance (EY's GenAI role names React; AskBase will give you React practice anyway).

**Done when:** you can ask a question in the UI, click a citation and see the page, and the same tools work from an MCP host.

---

### M9 · Observability and production habits (2 days)

**Do:**
- [ ] Trace every question: plan, tool calls, retrieved chunks, model calls, latency and tokens per step
- [ ] A simple dashboard or report: p50 and p95 latency, tokens per question, refusal rate, thumbs-down rate
- [ ] Caching for repeated retrieval and model calls
- [ ] Clear error handling: model timeout, empty retrieval, database down. Each case gives a safe message, never a made-up answer.

**Decision point D-019: tracing tool**
- Options: Langfuse (self-hosted) · Arize Phoenix · LangSmith free tier · OpenTelemetry with your own simple viewer
- Think about: what's free long-term, how easy it is to run locally, and what the jobs you're targeting use.

**Done when:** you can open any past question and see exactly what happened, step by step, and how long each step took.

---

### M10 · Packaging, deployment and write-up (3–4 days)

**Do:**
- [ ] Docker setup so the whole system starts with one command
- [ ] A live demo. A model running only on your laptop may need a hosted model for the demo, or precomputed answers for a fixed demo set; say which in the README.
- [ ] README, diagrams, results, demo GIF (section 13)
- [ ] DECISIONS.md complete, in your own words
- [ ] Tag v1.0.0, publish a GitHub Release, fill in the About box, pin the repo

**Decision point D-020: hosting**
- Options: Hugging Face Spaces · Render or Fly.io free tiers · a cloud provider's free credits
- Think about: whether your model and database can run there for free, cold starts, and the "cloud deployment" line many job descriptions include.

**Done when:** a stranger can run it from the README or open the live demo, and every decision record is filled in.

---

### Optional upgrades (after v1)

- **EY angle:** Redis as the vector store (if you didn't choose it in D-008), a coherence and relevance score in the eval, and PII masking in technician notes
- **Multimodal:** a vision model to read diagrams in manuals
- **FieldPilot:** a team of agents on top of MaintainIQ's MCP tools that triages tickets in a free ServiceNow developer instance

---

## 10. Evaluation

Your results table should cover:

| Area | Metrics |
|---|---|
| Retrieval | hit@5, MRR, by question type |
| Answers | correctness, citation accuracy, safety-note presence |
| Refusals | correct refusal rate, false refusal rate |
| Agent | routing accuracy (right sources used) |
| Robustness | planted prompt injections ignored; wrong-model questions handled |
| Judge | agreement between the LLM judge and your hand grades |
| Performance | p50 and p95 latency, tokens per question |

Ablation tables (each one is a decision you can defend):

1. Keyword vs vector vs hybrid vs hybrid + reranker
2. Chunking strategy A vs B
3. Fixed pipeline vs agent
4. Small vs medium model
5. With vs without the citation verifier

Report results honestly, including where the fancier option didn't help. "The reranker added 1.2 seconds for a 2-point gain, so I kept it only for 'both sources' questions" is exactly the judgement interviewers want to hear.

---

## 11. Testing strategy

| Layer | What to test |
|---|---|
| Ingestion | Page numbers, tables kept intact, warnings detected, re-runs don't duplicate |
| Retrieval | Error-code queries, symptom queries, model filtering, empty results |
| Tools | Parameter validation, read-only enforcement, SQL injection attempts rejected |
| Agent | Routing for each question type, with a fake model |
| Answering | Safety notes present, citations attached, refusal path, verifier drops unsupported claims |
| Security | Prompt injection in a work order note and in a manual chunk has no effect |
| API and MCP | Request validation, error responses, tool schemas |
| Evaluation | A smoke eval in CI with cached responses; the full eval run manually |

Never call a real model in unit tests. Use a fake model with scripted replies, so tests are fast, free and repeatable.

---

## 12. Security and safety

- **Safety content:** safety warnings are quoted exactly and shown first; the system never invents a procedure step, torque value or part number; when the manual doesn't cover something safety-related, it says so and tells the technician to consult a supervisor.
- **Database:** read-only user, parameterised queries only, no free-form SQL from the model.
- **Prompt injection:** retrieved text is treated as data; planted injections are part of the test set.
- **Data handling:** manuals and work orders stay local; nothing is sent to a hosted model unless you choose a hosted option, and the README says so.
- **Secrets:** environment variables only, secret scanning in CI.
- **Disclaimer:** the README states it's a portfolio demo, not certified for real machinery.

---

## 13. Write-up

### README structure

1. The problem in two sentences, plus the headline results
2. Demo GIF and live link
3. Architecture diagram
4. Example answer: question, safety notes, cited answer, tools used
5. Quickstart (Docker, under 5 commands)
6. Results and ablation tables
7. Data sources, licences, and the "real manuals, synthetic work orders" note
8. Limitations and what you'd do next

### DECISIONS.md

At least 15 decision records from section 9, in your own words. This is the main evidence of your engineering judgement.

---

## 14. Claude Code kickoff prompt

Put this brief in the repo at `docs/BUILD_BRIEF.md`, not the repo root, then start Claude Code with:

```
Read docs/BUILD_BRIEF.md in full. You are a senior AI engineer mentoring me on this project. I'm a QA engineer moving into AI engineering. My goals are to build a production-quality RAG and agent system AND to build my own decision-making skills, so I must be able to explain every choice in an interview.

Rules:
- Work one milestone at a time, starting with M0. Stop after each milestone for my review.
- Do NOT choose tools for me. At each decision point (D-001 to D-020):
  1. Ask for my requirement and my top options first.
  2. Point out options or risks I missed, without saying which you'd pick.
  3. Help me design and run a 1-2 hour spike comparing my top two options on real data from this project.
  4. Let me decide, then challenge my reasoning with 2-3 questions an interviewer might ask.
  5. Give your own recommendation only if I explicitly ask, and only after I've written mine.
- I write the decision records in DECISIONS.md myself. You review them and point out weak reasoning.
- One feature branch and pull request per milestone, small conventional commits, CI green before I merge.
- Use only free tools and free open-source models unless I decide otherwise. Never commit the manual PDFs.
- Never call a real model in unit tests; use a fake model with scripted replies.
- Safety rules from section 12 are non-negotiable in every milestone.
- Explain the code you write in plain English, so I can explain it in an interview.
- If anything in this brief is unclear, out of date, or there's a better approach, say so before building.

Start with M0.
```

---

## 15. Interview preparation

**About the design**
- "Why hybrid search instead of just vectors?" Error codes and part numbers need exact matches; symptoms need meaning. Show your ablation numbers.
- "How do you stop it making things up?" Evidence-only answering, the answerability check, the citation verifier, refusals, and the numbers that prove each one works.
- "Agent or fixed pipeline, and why?" Answer from your M7 comparison.
- "How do you know your LLM judge is right?" Your agreement rate against hand grades.

**About production**
- "What happens when the model times out or retrieval finds nothing?" Safe fallbacks, never a guess.
- "How would this work with 10,000 manuals?" Index versioning, metadata filters, incremental ingestion, caching.
- "How would you roll this out at a real factory?" Start with one machine type and a pilot crew, measure thumbs-down rate and time saved, involve senior technicians in writing the golden set. That's the forward deployed answer.

**About your decisions**
- "Which decision would you make differently now?" Have one ready, from your decision log.

---

## 16. Appendix: compare after you decide

Read this only after you've made and recorded your own decision for a milestone. These are common industry choices, not answers. If you chose differently and can explain why, that's a stronger interview answer than matching this list.

| Decision | Common choices |
|---|---|
| D-003 Database | PostgreSQL when vectors live in the same place; SQLite for the simplest local setup |
| D-005 PDF parsing | PyMuPDF for speed; Docling or Unstructured when tables matter |
| D-006 Chunking | Section-based chunks with tables kept whole; "small to search, large to answer" is popular |
| D-007 Embeddings | Small local sentence-transformer models are a common free default |
| D-008 Vector store | pgvector to keep one database; Qdrant when vector search is the main workload |
| D-010 Fusion | Reciprocal rank fusion, because it needs almost no tuning |
| D-011 Reranking | A small cross-encoder, kept only if the eval shows it earns its latency |
| D-012 Evaluation | Own harness for retrieval, plus Ragas or DeepEval for answer quality |
| D-013 Agent | Teams often ship a fixed pipeline first and add agent routing when the eval shows a need |
| D-017 API | FastAPI |
| D-019 Tracing | Langfuse or Phoenix for self-hosted, free tracing |