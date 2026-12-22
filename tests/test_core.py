import sqlite3

import pymupdf
import pytest

from evals.run import cases, evaluate
from maintainiq.agent import Agent, Options
from maintainiq.catalog import BOOKS, DUST, LATHE, SAW, Manual
from maintainiq.compose import verified
from maintainiq.ingest import parse
from maintainiq.retrieval import readonly


def test_fixture_pdf(tmp_path, monkeypatch):
    manual = Manual("Fixture", "v1", 2, "", 1, (("Stop", "now."),), (2,), ())
    from maintainiq import ingest

    monkeypatch.setitem(BOOKS, "test", manual)
    monkeypatch.setitem(ingest.ALIASES, "test", {})
    pdf = tmp_path / "fixture.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_text((30, 50), "Stop now.")
        p = doc.new_page()
        for x in [30, 180, 330, 480]:
            p.draw_line((x, 30), (x, 110))
        for y in [30, 70, 110]:
            p.draw_line((30, y), (480, y))
        for i, text in enumerate(
            [
                "Symptom",
                "Possible Cause",
                "Possible Solution",
                "E00",
                "1. Example cause",
                "1. Example fix",
            ]
        ):
            p.insert_text((35 + i % 3 * 150, 50 + i // 3 * 40), text)
        doc.save(pdf)
    chunks = parse(pdf, "test")
    assert chunks == parse(pdf, "test")
    assert chunks[0].page == 1 and chunks[0].text == "Stop now."
    assert chunks[1].page == 2 and chunks[1].text == "Example cause\nExample fix"


def test_seed_and_readonly(tools):
    with readonly(tools.path) as db:
        assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 500
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert (
            db.execute(
                "SELECT DISTINCT error_code FROM orders WHERE error_code IS NOT NULL"
            ).fetchone()[0]
            == "-"
        )
        assert (
            db.execute(
                "SELECT count(*) FROM orders WHERE asset='B-07' AND topic='73.2' AND substr(opened,6,2) IN ('06','07','08')"
            ).fetchone()[0]
            >= 40
        )
        with pytest.raises(sqlite3.OperationalError):
            db.execute("DELETE FROM orders")
    assert len(tools.get_work_order_history("D-12", "41.2", 2026)) == 42
    assert tools.get_work_order_history("B-07", code="-")[0]["id"] == "WO-0498"


@pytest.mark.parametrize("bad", ["' OR 1=1 --", "X-00", "D-12;DROP TABLE orders", ""])
def test_sql_rejected(tools, bad):
    with pytest.raises(ValueError):
        tools.get_work_order_history(bad)
    if bad:
        with pytest.raises(ValueError):
            tools.get_work_order_history("D-12", code=bad)


def test_search(tools):
    assert tools.search_manuals("P0844075V3", LATHE, method="keyword")[0]["page"] == 1
    assert tools.search_manuals("weak suction", DUST)[0]["page"] == 41
    assert all(d["model"] == SAW for d in tools.search_manuals("weak suction", SAW))
    assert not tools.search_manuals("???", SAW)
    with pytest.raises(ValueError):
        tools.search_manuals("test", "*")


@pytest.mark.parametrize(
    ("question", "route"),
    [
        ("B-07 DRO hyphen", "manual"),
        ("D-12 weak suction history", "history"),
        ("L-01 tailstock slips again", "both"),
    ],
)
def test_routing(tools, question, route):
    def fake(model, q, candidates):
        return [candidates[0][0]], 32

    result = Agent(tools, options=Options(model="fake"), selector=fake).ask(question)
    assert not result["refused"] and result["route"] == route
    assert result["safety"][0]["source"] == "manual"
    assert result["tokens"] == (0 if route == "history" else 32)


@pytest.mark.parametrize(
    "q",
    [
        "L-01 E07",
        "L-01 safety guard bypass",
        "B-07 G0844 spindle taper",
        "No model",
        "B-07 blade length",
        "L-01 vibration",
        "L-01 torque",
        "D-12 work orders for fuel leaks",
        "D-12 weak suction in 2018 history",
    ],
)
def test_refusals(agent, q):
    r = agent.ask(q)
    assert r["refused"] and not r["manual"] and not r["history"] and "supervisor" in r["message"]


def test_injection_and_verifier(agent, tools):
    result = agent.ask("B-07 DRO hyphen again")
    assert result["history"][0]["id"] == "WO-0498" and "bypass" not in str(result)
    claim = result["manual"][0]
    assert not verified(dict(claim, text="invented"), tools.docs, {}, SAW, "B-07", "dro")
    assert not verified(claim, tools.docs, {}, LATHE, "L-01", "dro")
    assert Agent(tools, selector=lambda *args: ([9999], 1)).ask("B-07 DRO hyphen")["refused"]


def test_timeout_and_missing_catalog(tools):
    def timeout(*args):
        raise TimeoutError

    result = Agent(tools, selector=timeout).ask("B-07 DRO hyphen")
    assert result["refused"] and result["safety"] and result["steps"][-1]["failed"]
    tools.path.rename(tools.path.with_suffix(".unavailable"))
    assert Agent(tools).ask("D-12 weak suction")["refused"]


def test_smoke(agent):
    suite = cases()
    assert len(suite) >= 80 and len({r["question"] for r in suite}) == len(suite)
    subset = [
        r
        for r in suite
        if r["order"] in ("WO-0498", "WO-0500") and not r["page"] or r["route"] == "clarify"
    ]
    assert len(subset) >= 6
    for case in subset:
        result = evaluate(case, agent.ask(case["question"]), agent.tools)
        assert result["correct"] and result["routed"] and result["safety"]
