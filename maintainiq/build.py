"""Download verified inputs once, then publish an atomic, reproducible snapshot."""

import argparse
import hashlib
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import astuple
from pathlib import Path

import httpx

from .catalog import BOOKS
from .config import DB, HOME, MANUALS, PACKAGE
from .embedding import Encoder
from .ingest import Chunk, parse
from .orders import seed

BASE = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/"
FILES = {
    HOME / "model.onnx": (
        BASE + "onnx/model_quint8_avx2.onnx",
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    ),
    HOME / "tokenizer.json": (
        BASE + "tokenizer.json",
        "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    ),
    **{
        MANUALS / f"{m}.pdf": (f"https://cdn0.grizzly.com/manuals/{m.lower()}_m.pdf", b.digest)
        for m, b in BOOKS.items()
    },
}


def prepare(download: bool):
    for path, (url, digest) in FILES.items():
        if not path.exists():
            if not download:
                raise FileNotFoundError(
                    f"{path} missing. Run python -m maintainiq.build --download"
                )
            print(f"Fetching {path.name}", flush=True)
            response = httpx.get(url, follow_redirects=True, timeout=120)
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest() != digest:
                raise ValueError(f"Review changed upstream file {path.name}")
            path.write_bytes(response.content)
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected revision of {path.name}")


def version() -> str:
    h = hashlib.sha256()
    for name in ("build", "orders", "catalog", "ingest", "embedding"):
        h.update((PACKAGE / f"{name}.py").read_bytes())
    return h.hexdigest()[:12]


def populate(db: sqlite3.Connection, chunks: list[Chunk], encoder):
    db.execute("PRAGMA foreign_keys=ON")
    seed(db)
    db.execute("CREATE TABLE metadata(version TEXT)")
    db.execute("INSERT INTO metadata VALUES(?)", (version(),))
    db.execute("""CREATE TABLE chunks(id INTEGER PRIMARY KEY,model TEXT REFERENCES models,
        page INTEGER,section TEXT,kind TEXT,topic TEXT,body TEXT,vector BLOB)""")
    db.execute("CREATE VIRTUAL TABLE terms USING fts5(section, body, tokenize='porter unicode61')")
    vectors = encoder.encode([c.section + " " + c.text for c in chunks])
    db.executemany(
        "INSERT INTO chunks VALUES(NULL,?,?,?,?,?,?,?)",
        [(*astuple(c), v.tobytes()) for c, v in zip(chunks, vectors, strict=True)],
    )
    db.execute("INSERT INTO terms(rowid,section,body) SELECT id,section,body FROM chunks")
    db.commit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--if-needed", action="store_true")
    args = parser.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    MANUALS.mkdir(parents=True, exist_ok=True)
    prepare(args.download)
    if args.if_needed and DB.exists():
        with closing(sqlite3.connect(DB)) as db:
            if db.execute("SELECT version FROM metadata").fetchone()[0] == version():
                return
    chunks = [c for m in BOOKS for c in parse(MANUALS / f"{m}.pdf", m)]
    print(f"Embedding {len(chunks)} passages", flush=True)
    with tempfile.TemporaryDirectory(dir=HOME) as folder:
        path = Path(folder) / "build.sqlite"
        with closing(sqlite3.connect(path)) as db:
            populate(db, chunks, Encoder())
        path.replace(DB)
    print(f"Ready · {version()} · 500 synthetic work orders")


if __name__ == "__main__":
    main()
