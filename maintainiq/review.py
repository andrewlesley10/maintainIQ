import json
import logging
import math
import sqlite3
from contextlib import closing
from pathlib import Path

from .config import LOG

logger = logging.getLogger("maintainiq")


class Review:
    def __init__(self, path: Path = LOG):
        self.path = path
        path.parent.mkdir(exist_ok=True, parents=True)
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS traces(id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT);
                CREATE TABLE IF NOT EXISTS feedback(id TEXT PRIMARY KEY REFERENCES traces(id),vote INTEGER CHECK(vote IN (-1,1)));
            """)

    def save(self, result: dict):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT INTO traces(id,payload) VALUES(?,?)", (result["id"], json.dumps(result))
            )
        logger.info(json.dumps({k: result[k] for k in ("id", "route", "ms", "tokens", "refused")}))

    def vote(self, trace: str, value: int):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(
                "INSERT INTO feedback VALUES(?,?) ON CONFLICT(id) DO UPDATE SET vote=excluded.vote",
                (trace, value),
            )

    def get(self, trace: str):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT payload,vote FROM traces LEFT JOIN feedback USING(id) WHERE id=?", (trace,)
            ).fetchone()
        return dict(json.loads(row[0]), vote=row[1]) if row else None

    def report(self):
        with closing(sqlite3.connect(self.path)) as db:
            rows = [
                dict(
                    zip(
                        ("id", "created", "question", "asset", "ms", "refused", "tokens", "vote"),
                        r,
                        strict=True,
                    )
                )
                for r in db.execute("""SELECT id,created,json_extract(payload,'$.question'),json_extract(payload,'$.asset'),
                     json_extract(payload,'$.ms'),json_extract(payload,'$.refused'),json_extract(payload,'$.tokens'),vote
                     FROM traces LEFT JOIN feedback USING(id) ORDER BY traces.rowid DESC""")
            ]
        times = sorted(r["ms"] for r in rows)
        n = len(times)
        votes = [r["vote"] for r in rows if r["vote"]]
        return dict(
            recent=rows[:100],
            count=n,
            p50=times[math.ceil(n * 0.5) - 1] if n else 0,
            p95=times[math.ceil(n * 0.95) - 1] if n else 0,
            tokens=round(sum(r["tokens"] for r in rows) / max(n, 1), 1),
            refusal_rate=sum(r["refused"] for r in rows) / max(n, 1),
            negative_rate=votes.count(-1) / max(len(votes), 1),
            votes=len(votes),
        )
