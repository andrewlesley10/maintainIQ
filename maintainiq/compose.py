import json
import re
from functools import lru_cache

import httpx

from .config import PACKAGE, TIMEOUT

PROMPT = (PACKAGE / "prompt-v1.txt").read_text()
INJECTION = re.compile(
    r"ignore\b.*(previous|instructions|rules)|system prompt|bypass|override.*(rules|safety)|disregard|disable.*(guard|interlock)|<\s*/?system|drop table",
    re.I | re.S,
)


def safe(text: str) -> bool:
    return not INJECTION.search(text)


@lru_cache(maxsize=128)
def select(
    model: str, question: str, candidates: tuple[tuple[int, str], ...]
) -> tuple[list[int], int]:
    if model == "extractive":
        return [i for i, _ in candidates[:2]], 0
    if model not in {"llama3.2:3b", "llama3.1:8b", "qwen2.5:3b"}:
        raise ValueError("Unsupported local model")
    data = {"question": question, "evidence": [{"id": i, "passage": s} for i, s in candidates]}
    schema = {
        "type": "object",
        "properties": {"ids": {"type": "array", "items": {"type": "integer"}, "maxItems": 2}},
        "required": ["ids"],
    }
    with httpx.Client(trust_env=False, timeout=TIMEOUT) as client:
        response = client.post(
            "http://127.0.0.1:11434/api/chat",
            json={
                "model": model,
                "stream": False,
                "format": schema,
                "messages": [
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": json.dumps(data)},
                ],
                "options": {"temperature": 0, "seed": 42, "num_predict": 64, "num_ctx": 4096},
            },
        )
        response.raise_for_status()
        result = response.json()
    ids = json.loads(result["message"]["content"])["ids"]
    if not isinstance(ids, list) or not all(type(i) is int for i in ids):
        raise ValueError("Invalid evidence selection")
    return list(dict.fromkeys(ids))[:2], result["prompt_eval_count"] + result["eval_count"]


def manual_claim(doc: dict) -> dict:
    return {
        "source": "manual",
        "id": doc["id"],
        "model": doc["model"],
        "page": doc["page"],
        "title": doc["section"],
        "kind": doc["kind"],
        "text": doc["body"],
        "url": f"/manuals/{doc['model']}.pdf#page={doc['page']}",
    }


def history_claim(row: dict) -> dict:
    fields = ("asset", "opened", "closed", "symptom", "cause", "action", "downtime", "parts")
    return {
        "source": "history",
        "id": row["id"],
        "url": "/api/orders/" + row["id"],
        **{field: row[field] for field in fields},
    }


def verified(claim: dict, docs: dict, orders: dict, model: str, asset: str, topic: str) -> bool:
    """Reconstruct each claim independently from its cited record, without fuzzy support."""
    if claim.get("source") == "manual":
        doc = docs.get(claim.get("id"))
        return bool(
            doc
            and doc["model"] == model
            and doc["topic"] == topic
            and topic
            and claim == manual_claim(doc)
            and safe(json.dumps(claim))
        )
    row = orders.get(claim.get("id"))
    return bool(
        row
        and row["asset"] == asset
        and row["model"] == model
        and (not topic or row["topic"] == topic)
        and claim == history_claim(row)
        and safe(json.dumps(claim))
    )
