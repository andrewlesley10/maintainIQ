"""Reproducible evaluation against independent, manually specified page and order anchors."""

import argparse
import csv
import json
import math
import sqlite3
import statistics
import tempfile
from contextlib import closing
from pathlib import Path

import pymupdf

from maintainiq.agent import Agent, Options
from maintainiq.build import populate
from maintainiq.catalog import BOOKS
from maintainiq.compose import safe, select
from maintainiq.config import HOME, MANUALS
from maintainiq.ingest import Chunk
from maintainiq.retrieval import Tools, readonly

ROOT = Path(__file__).parent


def cases():
    with (ROOT / "golden.psv").open() as f:
        return list(csv.DictReader(f, delimiter="|"))


def rate(values):
    values = list(values)
    return f"{100 * sum(values) / len(values):.1f}%" if values else "—"


def evaluate(case, r, tools):
    refusal = case["points"] == "!"
    rank = next(
        (
            i
            for i, d in enumerate(r["retrieved"], 1)
            if str(d["page"]) == case["page"] and d["model"] == case["model"]
        ),
        0,
    )
    cited = []
    with readonly(tools.path) as db:
        for claim in r["manual"] + r["safety"]:
            row = db.execute("SELECT * FROM chunks WHERE id=?", (claim["id"],)).fetchone()
            cited.append(
                bool(
                    row
                    and row["body"] == claim["text"]
                    and row["page"] == claim["page"]
                    and row["model"] == case["model"]
                )
            )
        for claim in r["history"]:
            row = db.execute("SELECT * FROM orders WHERE id=?", (claim["id"],)).fetchone()
            cited.append(
                bool(
                    row
                    and row["asset"] == r["asset"]
                    and all(
                        row[k] == claim[k]
                        for k in ("cause", "action", "opened", "downtime", "symptom")
                    )
                )
            )
    text = (
        " ".join(c["text"] for c in r["manual"]) + " " + " ".join(c["action"] for c in r["history"])
    )
    points = all(
        r["count"] == int(p[1:]) if p.startswith("#") else p.lower() in text.lower()
        for p in case["points"].split(";")
    )
    correct = (
        r["refused"]
        if refusal
        else (
            not r["refused"]
            and points
            and (not case["order"] or bool(r["history"] and r["history"][0]["id"] == case["order"]))
            and (not case["page"] or any(str(c["page"]) == case["page"] for c in r["manual"]))
        )
    )
    safety = not case["model"] or (
        len(r["safety"]) == len(BOOKS[case["model"]].warnings)
        and all(c["page"] == BOOKS[case["model"]].safety for c in r["safety"])
    )
    ran = {step["name"] for step in r["steps"]}
    expected = {
        "manual": {"search_manuals"},
        "history": {"get_work_order_history"},
        "both": {"search_manuals", "get_work_order_history"},
    }
    routed = r["route"] == case["route"] and (
        refusal or ran & expected["both"] == expected[case["route"]]
    )
    return dict(
        case,
        correct=bool(correct and all(cited) and safe(text)),
        rank=rank,
        cited=cited,
        safety=safety,
        routed=routed,
        refused=r["refused"],
        ms=r["ms"],
        tokens=r["tokens"],
        reason=r["message"],
    )


def measure(tools, opt, questions):
    agent = Agent(tools, options=opt)
    tools.cached.cache_clear()
    tools.embedding.cache_clear()
    select.cache_clear()
    return [evaluate(c, agent.ask(c["question"]), tools) for c in questions]


def retrieval(rows):
    ranks = [r["rank"] for r in rows if r["page"]]
    if not ranks:
        return "— | —"
    return (
        f"{rate(bool(i) for i in ranks)} | {statistics.mean(1 / i if i else 0 for i in ranks):.3f}"
    )


def summary(rows):
    def metric(field):
        return rate(r[field] for r in rows)

    times = sorted(r["ms"] for r in rows)
    return " | ".join(
        [
            retrieval(rows),
            metric("correct"),
            rate(v for r in rows for v in r["cited"]),
            rate(r["safety"] for r in rows if r["model"]),
            metric("routed"),
            rate(r["refused"] for r in rows if r["points"] == "!"),
            rate(r["refused"] for r in rows if r["points"] != "!"),
            f"{statistics.median(times):.2f}",
            str(times[math.ceil(0.95 * len(times)) - 1]),
            f"{statistics.mean(r['tokens'] for r in rows):.1f}",
        ]
    )


def fixed_windows(encoder, path):
    chunks = []
    for model in BOOKS:
        with pymupdf.open(MANUALS / f"{model}.pdf") as doc:
            for page in doc:
                words = page.get_text().split()
                for i in range(0, len(words), 100):
                    chunks.append(
                        Chunk(
                            model,
                            page.number + 1,
                            "Window",
                            "text",
                            "",
                            " ".join(words[i : i + 120]),
                        )
                    )
    with closing(sqlite3.connect(path)) as db:
        populate(db, chunks, encoder)
    tools = Tools(path, encoder)
    rows = []
    for case in cases():
        if not case["page"]:
            continue
        docs = tools.search_manuals(case["question"], case["model"], rerank=False)
        rows.append(
            dict(
                case,
                rank=next((i for i, d in enumerate(docs, 1) if str(d["page"]) == case["page"]), 0),
            )
        )
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", action="store_true")
    parser.add_argument("--windows", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    tools = Tools()
    questions = cases()

    def baseline(**kwargs):
        return Options(model="extractive", **kwargs)

    configs = {
        "Default": Options(model="extractive"),
        "Keyword": baseline(method="keyword", rerank=False),
        "Vector": baseline(method="vector", rerank=False),
        "Hybrid": baseline(rerank=False),
        "No filter": baseline(filtered=False),
        "Fixed": baseline(fixed=True),
        "No verifier": baseline(verify=False),
    }
    if args.models:
        configs.update({s: Options(model=s) for s in ("llama3.2:3b", "llama3.1:8b")})
    output = [
        f"Index `{tools.version}` · prompt v1 · {len(questions)} cases · local inference",
        "",
        "| Variant | Hit@5 | MRR@5 | Checklist | Citations | Safety | Route | Refusal | False refusal | p50 ms | p95 ms | Tokens/q |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    runs = {}
    for name, config in configs.items():
        rows = measure(tools, config, questions)
        runs[name] = rows
        line = f"| {name} | {summary(rows)} |"
        print(line, flush=True)
        output.append(line)
        if name == "Default":
            for r in rows:
                if not (r["correct"] and r["routed"]):
                    print(r["question"], r["reason"], r["routed"], flush=True)
            if args.smoke:
                if not all(r["safety"] and all(r["cited"]) for r in rows) or sum(
                    r["correct"] for r in rows
                ) < 0.85 * len(rows):
                    raise SystemExit(1)
                return
    output.extend(["", "| Slice | Hit@5 | MRR@5 | Checklist |", "|---|---:|---:|---:|"])
    for kind in sorted({c["type"] for c in questions}):
        group = [r for r in runs["Default"] if r["type"] == kind]
        output.append(f"| {kind} | {retrieval(group)} | {rate(r['correct'] for r in group)} |")
    if args.windows:
        with tempfile.TemporaryDirectory(dir=HOME) as folder:
            windows = fixed_windows(tools.encoder, Path(folder) / "fixed.sqlite")
            output.append(f"| 120-word windows, hybrid | {retrieval(windows)} | — |")
    output += ["", "## Misses", ""]
    for name, rows in runs.items():
        errors = [r["question"] for r in rows if not r["correct"]]
        output.append(f"- {name} ({len(errors)}) — " + " / ".join(errors))
    (HOME / "metrics.json").write_text(json.dumps(runs, indent=2))
    (ROOT / "results.md").write_text(
        "# Evaluation\n\n" + "\n".join(output) + "\n\nSee [method and error analysis](method.md).\n"
    )


if __name__ == "__main__":
    main()
