# MaintainIQ

[![CI](https://github.com/andrewlesley10/maintainIQ/actions/workflows/ci.yml/badge.svg)](https://github.com/andrewlesley10/maintainIQ/actions/workflows/ci.yml)

A technician needs to find a machine-specific check and see what the last shift actually tried. MaintainIQ searches three real equipment manuals and 500 synthetic work orders, displays the maintenance warnings first and links each answer to its sources.

**88 of 92 development cases passed** the default checklist. The expected PDF page appeared among the first five results for 54 of 55 page-anchored questions. [Read the failures and scoring limits](evals/method.md).

**Portfolio demo only.** This software is not certified for real machinery. The excerpts cannot establish that a task is safe. Read the complete applicable manual and consult qualified personnel before acting.

[Local demo](http://127.0.0.1:8741/) · [API docs](http://127.0.0.1:8741/docs) · [Decisions](DECISIONS.md) · [Problem and sample questions](docs/problem.md) · [Results](evals/results.md)

![MaintainIQ local interface, asset selection, activity and equipment views](docs/demo.gif)

## How it works

```mermaid
flowchart LR
    P[Local PDFs] --> I[Page extraction and table pairing]
    I --> E[MiniLM ONNX]
    E --> C[(Read-only SQLite catalog)]
    S[Seeded work orders] --> C
    U[Web / API / MCP] --> R[Identity and routing]
    R --> W[Maintenance warnings]
    R --> H[Asset and repair tools]
    R --> M[FTS5 + vector search + rerank]
    C --> W & H & M
    W & H & M --> A[Extractive composer or local ID selector]
    A --> V[Scope and citation verification]
    V --> O[Answer or refusal]
    O --> T[(Local traces and votes)]
```

The application serves a tablet-friendly web UI and JSON API. A separate stdio process exposes the same Python tools to MCP. The agent chooses a single model before retrieving evidence. Its manual answer path accepts reviewed topics only. **Equipment → Search manual pages** provides broader direct lookup, including material outside the answer path. Use the linked PDF to verify context.

### Try a real example

> D-12 has weak suction again. What should I check?

1. The first panel quotes the two maintenance warnings from [G1029Z2, PDF page 38](https://cdn0.grizzly.com/manuals/g1029z2_m.pdf#page=38).
2. The next panel shows two matched cause and solution pairs from [PDF page 41](https://cdn0.grizzly.com/manuals/g1029z2_m.pdf#page=41).
3. Repair history shows that emptying bags left suction low in [WO-0499](http://127.0.0.1:8741/api/orders/WO-0499). The follow-up recorded a cleared duct restriction in [WO-0500](http://127.0.0.1:8741/api/orders/WO-0500).
4. Expand **Tools and evidence** for the plan, source pages, tool durations, version and token counts. Reopen the answer from Activity to review the trace or change a vote.

Try “What is the spindle taper on G0844?”, “B-07 shows a minus sign on the DRO again” or “B-07 shows E07”. The final question should produce a refusal.

## Quickstart

Review the [input manifest and use restrictions](data/manuals/README.md) first. Run from the repository root. The first build needs network access for packages, three manufacturer PDFs and the embedding files. Subsequent searches and answers are local. No API key or Ollama installation is needed for the default mode.

### Docker Compose

```sh
docker compose up --build
```

Open [localhost:8741](http://127.0.0.1:8741/) after the first index build. Compose binds only to loopback. Two named volumes persist the catalog, model, manuals and feedback. Stop with `docker compose down`. If the native app is already running, use `MAINTAINIQ_PORT=8742 docker compose up --build -d` and open [localhost:8742](http://127.0.0.1:8742/). The two installations keep separate traces and feedback.

On Macs using Colima, run `colima start` before Compose after a reboot. These commands check readiness and run the 92-case evaluation inside the running container.

```sh
docker compose ps
docker compose exec -T maintainiq python -m evals.run --smoke
```

The Apple Silicon Docker test built the catalog from empty volumes, passed the desktop and mobile Chrome checks, and reproduced 88/92 checklist passes. Recreating the container retained the catalog, saved answers and feedback.

### Native setup with uv

```sh
uv sync --frozen
uv run --frozen python -m maintainiq.build --download --if-needed
uv run --frozen uvicorn maintainiq.api:app --host 127.0.0.1 --port 8741
```

The lock targets Python 3.12–3.13. The repo selects 3.12. Rebuild offline with `uv run --frozen python -m maintainiq.build`. A temporary database is populated and atomically replaces the catalog. Restart the HTTP and MCP processes after rebuilding to refresh their in-memory snapshots.

### Interfaces

```sh
curl -sS http://127.0.0.1:8741/api/ask -H 'Content-Type: application/json' \
  -d '{"asset_id":"D-12","question":"What fixed weak suction last time?"}'
```

| Interface | Use |
|---|---|
| `GET /health` | Check catalog version and configured model |
| `GET /api/assets` and `GET /api/assets/{id}` | Browse six synthetic assets |
| `GET /api/assets/{id}/history?year=2026` | Retrieve bounded structured history |
| `GET /api/search?model=G0844&q=spindle` | Inspect ranked raw passages |
| `GET /api/orders/{id}` | Inspect a source record including untrusted technician notes |
| `GET /api/report` and `GET /api/traces/{id}` | Inspect performance and saved evidence |
| `POST /api/traces/{id}/feedback` | Submit a JSON object with a vote of 1 or -1 |
| `GET /openapi.json` | Local schema, also usable when the Swagger UI CDN is unavailable |

**MCP.** Start `uv run --frozen python -m maintainiq.mcp` from the repository root, or configure a stdio host with the absolute repository path. The tools are `ask`, `get_asset`, `get_work_order_history` and `search_manuals`. Only `ask` returns a verified answer. Treat raw records as untrusted data. Manual URLs are relative to the local HTTP service.

```json
{
  "mcpServers": {
    "maintainiq": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/maintainIQ", "run", "--frozen", "python", "-m", "maintainiq.mcp"]
    }
  }
}
```

**Optional local model.** Copy `.env.example` to `.env` for the native service. Set `MAINTAINIQ_MODEL=llama3.2:3b` with that model already installed in a local Ollama server. The selector also accepts `llama3.1:8b` or `qwen2.5:3b`. Review the chosen model's license. Only the question and eligible manual excerpts go to loopback port 11434. Untrusted work-order notes are excluded. Timeouts, malformed choices and missing evidence produce a refusal. Leave the setting blank for deterministic extraction. Compose uses extraction by default.

## Evaluation

| Measure | Target | Measured |
|---|---:|---:|
| Hit@5 | ≥90% | 98.2% |
| Checklist correctness | ≥85% | 95.7% |
| Citation fidelity to stored records | ≥95% | 304/304 |
| Correct refusal | ≥90% | 23/23 |
| False refusal | <10% | 3/69 |
| Known-model warning presence | 100% | 88/88 |
| Route score | ≥90% | 92/92 |
| Median latency | <10 s | 3.09 ms |

Measurements use a loaded local index, exclude HTTP and persistence, and include fast refusal paths. The default makes zero generative model calls. These are regression checks, with no independent human correctness grades or LLM judge.

| Retrieval experiment | Hit@5 | MRR@5 |
|---|---:|---:|
| Keyword | 85.5% | 0.780 |
| Vector | 94.5% | 0.891 |
| Hybrid, fixed windows | 78.2% | 0.622 |
| Hybrid, structured chunks | 92.7% | 0.877 |
| Hybrid with topic expansion and reranking | 98.2% | 0.973 |
| Same without retrieval model filter | 98.2% | 0.869 |

| System experiment | Checklist | Route | p95 ms | LLM tokens/question |
|---|---:|---:|---:|---:|
| Default, routed extraction | 95.7% | 100% | 4.75 | 0 |
| Fixed tools | 95.7% | 67.4% | 4.83 | 0 |
| Final verifier disabled | 95.7% | 100% | 4.07 | 0 |
| Without topic expansion and reranking | 84.8% | 100% | 3.14 | 0 |
| Llama 3.2 3B selector | 83.7% | 100% | 1,254.76 | 133.2 |
| Llama 3.1 8B selector | 83.7% | 100% | 25,885.35 | 115.2 |

The larger model timed out six times. The same-asset history and safety checks remain active in every mode. [Full results](evals/results.md) include slice scores and failed questions.

### Reproduce

```sh
uv run --frozen pytest -q
uv run --frozen ruff check . && uv run --frozen ruff format --check .
uv run --frozen mypy maintainiq evals
uv run --frozen python -m evals.run --smoke
uv run --frozen python -m evals.run --windows
```

The last command regenerates `evals/results.md` and writes per-case scores to `.local/metrics.json`. Add `--models` to include the two tested Ollama models. It can take several minutes. Run `uv run --frozen python tests/browser.py` with Chrome and the service running to exercise both viewport sizes. This creates local traces and a vote. The tests in pytest use a temporary fixture catalog, fake embeddings and scripted model choices. CI checks pull requests and provides a manual workflow for full corpus evaluation without Ollama. Enable hooks with `uv run --frozen pre-commit install`.

## Data and boundaries

**Manuals are real. Work orders and assets are synthetic.** The [manifest](data/manuals/README.md) lists download links and revisions. The [MaintNet paper](https://arxiv.org/abs/2005.12443) informed the abbreviations and noisy notes. No logbook dataset was imported. The generator plants recurring D-12 suction problems, summer B-07 motor overheating and an instruction injection in WO-0498. The G0919 controller uses a minus indicator. The brief's example compressor and E07 are outside this catalog.

- [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) runs locally through ONNX Runtime. PDFs, vectors, weights, feedback, traces and environment files are ignored by Git. No PDF is included in the image. The application opens the catalog read-only and writes traces to a separate SQLite file.
- The UI has no login. Keep it private. Questions, answers and votes persist in `.local/review.sqlite` until the operator removes or archives it. A connected MCP host may have its own data policies. The live demo is local only.
- V1 covers English, one question at a time, reviewed fault categories, selected specifications, maintenance passages and history by year. It cannot interpret diagrams or certify procedure completeness. Direct search is broader than answer coverage. Unsupported wording can cause refusal, and a matching topic can still produce incomplete advice.
- Next steps include independent technician grading, broader terminology, rights-cleared public demo content, role-based access, richer diagram support, live sensor context and a separate approval flow for any future work-order writes.

See the [original brief](docs/BUILD_BRIEF.md) and [data model](docs/schema.md).
