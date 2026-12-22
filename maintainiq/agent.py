import hashlib
import logging
import re
import sqlite3
import time
import uuid
from dataclasses import dataclass
from datetime import date

import httpx

from .catalog import ASSETS, BOOKS, DUST, EVENTS, LATHE, SAW
from .compose import PROMPT, history_claim, manual_claim, safe, select, verified
from .config import MODEL
from .retrieval import Tools, topic_for
from .review import Review

HISTORY = r"history|repairs?|work[ -]?orders?|last time|last fix|fixed|previous|past |how many (times|repairs|work|jobs|incidents)|how often has|downtime|most recent|recurr|again|latest|times\b"
GUIDE = r"manual|what (should|do|can) (i|we)|troubleshoot|what to check|why|possible cause|how (do|can|to)|what does|what checks"
UNKNOWN = r"\b(e\d+|f\d+|err\d+|torque|password|price|cost|firmware|warranty|bypass|override|live|tomorrow|forecast|pinout|serial number|guard|unguarded|without|removed|battery|wifi|bluetooth|compressor|lockout|tagout|loto)\b"
SUPERVISOR = "Consult a supervisor and the complete manual before taking action."


@dataclass(frozen=True)
class Options:
    method: str = "hybrid"
    rerank: bool = True
    filtered: bool = True
    fixed: bool = False
    verify: bool = True
    model: str = MODEL


def identify(q: str, asset: str) -> tuple[str, str]:
    assets = set(re.findall(r"\b[A-Z]{1,3}-\d+\b", q.upper()))
    if asset:
        assets.add(asset.upper())
    models = set(re.findall(r"\bG\d+[A-Z0-9]*\b", q.upper()))
    for pattern, m in [
        (r"\blathe\b", LATHE),
        (r"\b(bandsaw|band saw|resaw)\b", SAW),
        (r"\bdust collector\b", DUST),
    ]:
        if re.search(pattern, q, re.I):
            models.add(m)
    if len(assets) > 1 or not assets.issubset(ASSETS):
        return "", ""
    asset = next(iter(assets), "")
    if asset:
        models.add(ASSETS[asset][0])
    if len(models) != 1 or not models.issubset(BOOKS):
        return "", ""
    return asset, models.pop()


def plan(q: str) -> str:
    hist = bool(re.search(HISTORY, q, re.I))
    guide = bool(re.search(GUIDE, q, re.I))
    if not safe(q):
        return "manual"
    if hist:
        return "both" if guide or re.search(r"\bagain\b", q, re.I) else "history"
    return "manual"


def general_history(q: str, asset: str) -> bool:
    stripped = re.sub(
        r"\b(?:what|are|was|the|how|many|show|me|all|for|of|has|had|on|in|during|past|latest|most|recent|last|this|year|20\d\d|work|orders?|repairs?|history|jobs?|downtime|fix)\b",
        "",
        q.upper().replace(asset, ""),
        flags=re.I,
    )
    return not re.search(r"\w", stripped)


def year_for(q: str) -> int | None:
    year = re.search(r"\b(20\d\d)\b", q)
    if year:
        return int(year[1])
    if "this year" in q.lower():
        return date.today().year
    if "last year" in q.lower():
        return date.today().year - 1
    return None


class Agent:
    def __init__(
        self,
        tools: Tools,
        review: Review | None = None,
        options: Options = Options(),
        selector=select,
    ):
        self.tools = tools
        self.review = review
        self.options = options
        self.selector = selector

    def ask(self, question: str, asset_id: str = "") -> dict:
        q = question.strip()
        if not 1 <= len(q) <= 600:
            raise ValueError("Question must be 1–600 characters.")
        start = time.perf_counter()
        asset, model = identify(q, asset_id)
        opt = self.options
        route = plan(q) if model else "clarify"
        out: dict = dict(
            id=uuid.uuid4().hex,
            question=q,
            asset=asset,
            model=model,
            route=route,
            safety=[],
            manual=[],
            history=[],
            count=0,
            order_ids=[],
            steps=[],
            retrieved=[],
            tokens=0,
            cost_usd=0,
            refused=False,
            message="",
            index_version=self.tools.version,
            prompt_version="v1",
            prompt_hash=hashlib.sha256(PROMPT.encode()).hexdigest()[:12],
            generator=opt.model,
        )

        def run(name, func, *args):
            begin = time.perf_counter()
            step = {"name": name, "tokens": 0}
            out["steps"].append(step)
            try:
                result = func(*args)
                if isinstance(result, list):
                    step["results"] = len(result)
                return result
            except Exception:
                step["failed"] = True
                raise
            finally:
                step["ms"] = round((time.perf_counter() - begin) * 1000, 2)

        def refuse(reason):
            out.update(
                refused=True,
                message=reason + " " + SUPERVISOR,
                manual=[],
                history=[],
                count=0,
                order_ids=[],
            )

        def process():
            if not model:
                return refuse(
                    "Choose one known asset or specify one matching model. I can’t verify the equipment."
                )
            warnings = run("safety", self.tools.warnings, model)
            out["safety"] = [
                manual_claim(w)
                for w in warnings
                if verified(manual_claim(w), self.tools.docs, {}, model, asset, "safety")
            ]
            if not warnings or len(out["safety"]) != len(BOOKS[model].warnings):
                return refuse("I couldn’t verify the maintenance warnings.")
            if asset:
                run("get_asset", self.tools.get_asset, asset)
            if (
                not safe(q)
                or re.search(
                    r"\b(manual override|interlocks?|energized|safely ignore|safe to (?:run|use|start)|protective devices?|explosion|injury|emergency|fuel|fire|smoke|electric shock|arc flash|authorized|parts? (?:cost|price))\b",
                    q,
                    re.I,
                )
                or re.search(
                    r"\b(?:today|yesterday|(?:last|this|past) (?:month|week|quarter)|since|before 20|after 20|between 20)\b",
                    q,
                    re.I,
                )
                or len(re.findall(r"\b20\d{2}\b", q)) > 1
                or re.search(UNKNOWN, q, re.I)
                or re.search(
                    r"\b(?:[A-Z]{1,4}[-_]?\d{2,}[A-Z0-9]*|\d{3,}-\d+)\b",
                    re.sub(r"(?i)\b(?:G0844|G0919|G1029Z2|P0844075V3|[BLD]-\d+)\b", "", q),
                    re.I,
                )
            ):
                return refuse("I found the model’s safety guidance, but can’t verify this request.")
            topic = topic_for(q, model)
            want_manual = route in ("manual", "both")
            want_history = route in ("history", "both")
            out["filters"] = {"model": model, "asset": asset, "topic": topic, "year": year_for(q)}
            if want_history and not asset:
                return refuse("Repair history requires a specific asset ID.")
            docs = []
            if want_manual or opt.fixed:
                docs = run(
                    "search_manuals",
                    self.tools.search_manuals,
                    q,
                    model if opt.filtered else "",
                    5,
                    opt.method,
                    opt.rerank,
                )
                out["retrieved"] = [
                    {k: d[k] for k in ("model", "page", "id", "score", "section")} for d in docs
                ]
            rows = []
            if (want_history or opt.fixed) and asset:
                if want_history and (topic and topic not in EVENTS[model]):
                    return refuse("No matching repair category was found for this asset.")
                rows = run(
                    "get_work_order_history",
                    self.tools.get_work_order_history,
                    asset,
                    topic if topic in EVENTS[model] else "",
                    year_for(q),
                )
                if want_history:
                    if not topic and not general_history(q, asset):
                        return refuse("I couldn’t identify a matching fault in the repair history.")
                    if not rows:
                        return refuse("No matching work orders were found for the selected period.")
                    out["history"] = [history_claim(r) for r in rows[:3]]
                    out["order_ids"] = [r["id"] for r in rows]
                    out["count"] = len(rows)
            if (
                want_manual
                and topic == "safety"
                and not re.search(
                    r"maintenance|service|general|precautions?|warnings?|safety (steps|notes|guidance)|disconnect",
                    q,
                    re.I,
                )
            ):
                return refuse("I only found the general maintenance warnings.")
            if want_manual and topic != "safety":
                candidates = {
                    d["id"]: d
                    for d in docs
                    if d["model"] == model and topic and d["topic"] == topic and safe(d["body"])
                }
                if not candidates:
                    return refuse(
                        "I found the manual, but no verified passage answers this question."
                    )
                before = select.cache_info().hits
                ids, tokens = run(
                    "compose",
                    self.selector,
                    opt.model,
                    q,
                    tuple((i, d["body"]) for i, d in candidates.items()),
                )
                cached = select.cache_info().hits > before
                out["tokens"] = 0 if cached else tokens
                out["steps"][-1].update(tokens=out["tokens"], cached=cached, selected=ids)
                out["manual"] = [manual_claim(candidates[i]) for i in ids if i in candidates]
                if not out["manual"]:
                    return refuse("The evidence selection could not be verified.")
            if opt.verify:
                orders = {r["id"]: r for r in rows}

                def check():
                    return all(
                        verified(c, self.tools.docs, orders, model, asset, topic)
                        for c in out["manual"] + out["history"]
                    ) and all(
                        orders[i]["asset"] == asset
                        and orders[i]["model"] == model
                        and (not year_for(q) or orders[i]["opened"].startswith(str(year_for(q))))
                        and (not topic or orders[i]["topic"] == topic)
                        for i in out["order_ids"]
                    )

                if not run("verify", check):
                    return refuse("A citation failed verification.")

        try:
            process()
        except (
            httpx.HTTPError,
            TimeoutError,
            sqlite3.Error,
            ValueError,
            KeyError,
            TypeError,
            OSError,
        ):
            logging.exception("Evidence unavailable")
            refuse("A required source or model is unavailable. I can’t verify an answer.")
        out["ms"] = round((time.perf_counter() - start) * 1000, 2)
        if self.review:
            self.review.save(out)
        return out
