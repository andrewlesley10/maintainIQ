"""Convert pinned manuals to searchable passages and reviewed answer units."""

import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from .catalog import ALIASES, BOOKS, DUST, LATHE, SAW


@dataclass(frozen=True)
class Chunk:
    model: str
    page: int
    section: str
    kind: str
    topic: str
    text: str


def clean(text: str) -> str:
    return " ".join(re.sub(r"\xad\s*", "", text).split())


def passage(text: str, start: str, end: str) -> str:
    pos = text.index(start)
    return text[pos : text.index(end, pos) + len(end)]


def numbered(cell: str) -> dict[int, str]:
    return {
        int(i): clean(t) for i, t in re.findall(r"(?ms)^\s*(\d+)\.\s*(.*?)(?=^\s*\d+\.\s|\Z)", cell)
    }


def table_rows(page, model: str):
    num = page.number + 1
    tables = page.find_tables().tables
    if not tables:
        raise ValueError(f"Missing table {model} p{num}")
    for row, cells in enumerate(tables[0].extract()):
        if not all(cells[:3]) or cells[0] == "Symptom":
            continue
        symptom = clean(cells[0])
        causes, fixes = map(numbered, cells[1:3])
        for i in sorted(causes.keys() & fixes.keys()):
            if model == DUST and num == 41 and row == 2 and i == 2:
                continue  # canister variant only
            yield Chunk(model, num, symptom, "fault", f"{num}.{row}", f"{causes[i]}\n{fixes[i]}")


def specifications(page, model: str):
    num = page.number + 1
    if model == DUST:
        for cells in page.find_tables().tables[0].extract()[1:]:
            # Merged spec cells span rightward. The final populated cell owns the last column.
            values = [clean(v) for v in cells[1:] if v]
            if values and cells[0] and len(cells) == 4:
                label = clean(cells[0])
                yield Chunk(model, num, "Specifications", "spec", label, f"{label} · {values[-1]}")
    else:
        section = "Specifications"
        for line in page.get_text().splitlines():
            pair = re.split(r"\.{4,}", line)
            if len(pair) == 2:
                label, value = map(clean, pair)
                yield Chunk(model, num, section, "spec", label, f"{label} · {value}")
            elif line.strip() and len(line) < 44:
                section = line.strip().rstrip(":")


EXTRACTS = {
    (LATHE, 35): [
        ("daily", "Daily", "quill."),
        ("monthly", "Monthly", "wear."),
        ("bearings", "All bearings", "additional lubrication."),
        ("quill", "Use the tailstock handwheel", "surfaces of the quill."),
    ],
    (LATHE, 1): [("tach", "P0844075V3", "V3.07.21")],
    (SAW, 60): [
        ("daily", "Daily Maintenance", "unsafe condition."),
        ("weekly", "Weekly Maintenance", "blade guides."),
        ("monthly", "Monthly Check", "Page 68."),
        ("conveyor", "Conveyor Belt:", "protected areas."),
    ],
    (SAW, 57): [("dro", "If the DRO shows", "offending controller.")],
    (DUST, 38): [
        ("daily", "Daily Check:", "unsafe condition."),
        ("bearings", "Since all bearings", "lubricate them."),
        ("bags", "Always empty", "serious health problems."),
    ],
}


def parse(path: Path, model: str) -> list[Chunk]:
    book = BOOKS[model]
    chunks = []
    section = "Introduction"
    with pymupdf.open(path) as doc:
        if len(doc) != book.pages:
            raise ValueError("Manual revision changed")
        for page in doc:
            num = page.number + 1
            raw = page.get_text()
            text = clean(raw)
            heading = re.search(r"(?m)^SECTION \d+: [A-Z &/]+", raw)
            if heading:
                section = clean(heading[0]).title()
            if num == book.safety:
                for start, end in book.warnings:
                    quote = passage(text, start, end).replace("person- al", "personal")
                    chunks.append(
                        Chunk(model, num, "Maintenance safety", "warning", "safety", quote)
                    )
            for key, start, end in EXTRACTS.get((model, num), []):
                chunks.append(
                    Chunk(
                        model,
                        num,
                        "DRO error"
                        if key == "dro"
                        else "Revised parts"
                        if key == "tach"
                        else "Maintenance",
                        "procedure",
                        key,
                        passage(text, start, end),
                    )
                )
            if num in book.faults:
                chunks.extend(table_rows(page, model))
                continue
            if num in book.specs:
                chunks.extend(specifications(page, model))
                continue
            # General text remains searchable, but never autonomously becomes a procedure.
            for block in page.get_text("blocks"):
                body = clean(block[4])
                if len(body) < 45:
                    continue
                kind = (
                    "caution"
                    if re.search(r"\b(WARNING|DANGER|CAUTION|DISCONNECT)\b", body)
                    else "text"
                )
                chunks.append(Chunk(model, num, section, kind, "", body))
    missing = set(ALIASES[model]) - {c.topic for c in chunks}
    if missing:
        raise ValueError(f"Unmatched evidence for {model}: {missing}")
    return chunks
