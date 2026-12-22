"""Read-only tools. Model filters apply before rank fusion."""

import re
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path

import numpy as np

from .catalog import ALIASES, ASSETS, BOOKS, DUST, LATHE, SAW
from .config import DB
from .embedding import Encoder

SPEC = {
    LATHE: {
        "spindle taper": "Spindle Taper",
        "spindle thread size": "Spindle Thread Size",
        "spindle bore": "Spindle Bore",
        "swing over bed": "Swing Over Bed",
        "between centers": "Distance Between Centers",
        "spindle speed range": "Spindle Speed Range",
        "tool rest width": "Tool Rest Width",
        "horsepower": "Horsepower",
        "power requirement": "Power Requirement",
        "full.load current": "Full-Load Current Rating",
        "minimum circuit": "Minimum Circuit Size",
        "footprint": "Footprint (Length x Width)",
    },
    SAW: {
        "blade length": "Standard Blade Length",
        "blade thickness": "Blade Thickness",
        "blade width": "Blade Width",
        "feed speed": "Feed Speed",
        "blade speed": "Blade Speeds",
        "conveyor belt width": "Conveyor Belt Width",
        "conveyor belt length": "Conveyor Belt Length",
        "power requirement": "Power Requirement",
        "prewired voltage": "Prewired Voltage",
        "full.load current": "Full-Load Current Rating",
    },
    DUST: {
        "suction capacity|cfm|air capacity": "Air Suction Capacity",
        "static pressure": "Maximum Static Pressure",
        "horsepower": "Horsepower",
        "voltage": "Voltage",
        "amps": "Amps",
        "main inlet": "Main Inlet Size",
        "impeller construction|impeller material": "Impeller Construction Material",
        "motor speed": "Speed",
    },
}

STOP = set(
    "i me my is it and or what does how a the this why any have for last on time to of was do in history again check manual should with fixed say about shows".split()
)


def words(q: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", q.lower()) if w not in STOP and len(w) > 1][:48]


def topic_for(q: str, model: str) -> str:
    # Canonicalize dimensional questions before matching the reviewed specification labels.
    for adj, noun in (("wide", "width"), ("thick", "thickness"), ("long", "length")):
        q = re.sub(
            rf"(?:how {adj} is|{noun} of) (?:the )?(tool rest|blade|conveyor belt)",
            rf"\1 {noun}",
            q,
            flags=re.I,
        )
    if model == SAW and re.search(r"dro.*(?:shows|displays|reads) .?[-−]", q, re.I):
        return "dro"
    for pattern, label in SPEC.get(model, {}).items():
        if re.search(pattern, q, re.I):
            return label
    for topic, pattern in ALIASES.get(model, {}).items():
        if re.search(pattern, q, re.I):
            return topic
    return ""


def readonly(path: Path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    return closing(db)


def valid_asset(asset: str):
    if asset not in ASSETS:
        raise ValueError("Unknown asset ID")


class Tools:
    def __init__(self, path: Path = DB, encoder=None):
        self.path = path
        self.encoder = encoder or Encoder()
        with readonly(path) as db:
            self.version = db.execute("SELECT version FROM metadata").fetchone()[0]
            rows = db.execute("SELECT * FROM chunks ORDER BY id").fetchall()
        self.docs = {r["id"]: {k: r[k] for k in r.keys() if k != "vector"} for r in rows}
        self.matrix = np.stack([np.frombuffer(r["vector"], dtype=np.float32) for r in rows])
        self.by_model = {
            m: np.array([i for i, d in self.docs.items() if not m or d["model"] == m], dtype=int)
            for m in ["", *BOOKS]
        }
        self.cached = lru_cache(maxsize=256)(self._rank)
        self.embedding = lru_cache(maxsize=256)(lambda q: self.encoder.encode([q])[0])

    def get_asset(self, asset: str) -> dict:
        valid_asset(asset)
        with readonly(self.path) as db:
            return dict(db.execute("SELECT * FROM assets WHERE id=?", (asset,)).fetchone())

    def get_work_order_history(
        self, asset: str, topic: str = "", year: int | None = None, code: str = "", limit: int = 500
    ) -> list[dict]:
        valid_asset(asset)
        if not 1 <= limit <= 500 or (year is not None and not 1900 <= year <= 2100):
            raise ValueError("Invalid history range")
        if code not in ("", "-") or (topic and topic not in ALIASES[ASSETS[asset][0]]):
            raise ValueError("Unknown fault")
        with readonly(self.path) as db:
            result = db.execute(
                """SELECT o.*, COALESCE(group_concat(p.name, ', '),'') AS parts
                FROM orders o LEFT JOIN order_parts op ON op.wo=o.id LEFT JOIN parts p ON p.id=op.part
                WHERE asset=:asset AND (:topic='' OR topic=:topic)
                AND (:year IS NULL OR substr(opened,1,4)=CAST(:year AS TEXT))
                AND (:code='' OR error_code=:code)
                GROUP BY o.id ORDER BY opened DESC,o.id DESC LIMIT :limit""",
                dict(asset=asset, topic=topic, year=year, code=code, limit=limit),
            )
            return [dict(row) for row in result]

    def warnings(self, model: str) -> list[dict]:
        return [d for d in self.docs.values() if d["model"] == model and d["kind"] == "warning"]

    def search_manuals(
        self,
        question: str,
        model: str = "",
        limit: int = 5,
        method: str = "hybrid",
        rerank: bool = True,
    ) -> list[dict]:
        if (
            model not in self.by_model
            or not 1 <= limit <= 30
            or method not in ("keyword", "vector", "hybrid")
            or not 1 <= len(question.strip()) <= 600
        ):
            raise ValueError("Invalid search parameters")
        return [
            dict(self.docs[i], score=round(s, 6))
            for i, s in self.cached(question, model, method, rerank)[:limit]
        ]

    def _rank(self, q, model, method, rerank):
        tokens = words(q)
        if not tokens:
            return []
        ranks = []
        if method != "vector":
            with readonly(self.path) as db:
                query = " OR ".join('"' + t + '"' for t in sorted(set(tokens)))
                rows = db.execute(
                    """SELECT terms.rowid FROM terms JOIN chunks ON chunks.id=terms.rowid
                   WHERE terms MATCH ? AND (?='' OR chunks.model=?)
                   ORDER BY bm25(terms,2,1),terms.rowid LIMIT 80""",
                    (query, model, model),
                )
                ranks.append([r[0] for r in rows])
        if method != "keyword":
            ids = self.by_model[model]
            scores = self.matrix @ self.embedding(q)
            ranks.append(ids[np.argsort(-scores[ids - 1], kind="stable")[:80]].tolist())
        fused: dict[int, float] = {}
        for rank in ranks:
            for pos, i in enumerate(rank):
                fused[i] = fused.get(i, 0) + 1 / (20 + pos)
        if rerank:
            topics = {m: topic_for(q, m) for m in BOOKS}
            # Recall exact symptom aliases even when a technician uses shop shorthand.
            position: dict[str, int] = {}
            for idx in self.by_model[model]:
                doc = self.docs[int(idx)]
                if doc["topic"] and doc["topic"] == topics[doc["model"]]:
                    key = doc["model"]
                    pos = position.get(key, 0)
                    position[key] = pos + 1
                    boost = 0.3 / (1 + pos) if doc["kind"] == "fault" else 0
                    focused = set(tokens) & set(words(doc["body"])) - set(
                        "suction dust collector motor blade machine workpiece spindle speed".split()
                    )
                    fused[int(idx)] = (
                        0.25 + boost + 0.35 * bool(focused) + 0.2 * fused.get(int(idx), 0)
                    )
            for i in fused:
                d = self.docs[i]
                overlap = set(tokens) & set(words(d["section"] + " " + d["body"]))
                fused[i] += 0.007 * len(overlap)
        return sorted(fused.items(), key=lambda item: (-item[1], item[0]))
