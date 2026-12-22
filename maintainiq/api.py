import logging
import sqlite3
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .catalog import ASSETS, BOOKS
from .config import MANUALS, PACKAGE
from .retrieval import readonly
from .service import service

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="MaintainIQ", version="1.0.0", redoc_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver", "[::1]"]
)
app.mount("/static", StaticFiles(directory=PACKAGE / "static"), name="static")


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=600)
    asset_id: str | None = Field(default=None, pattern=r"^[A-Za-z]-\d{2}$")


class Vote(BaseModel):
    vote: Literal[-1, 1]


@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
        }
    )
    if request.url.path == "/docs":
        # Swagger UI is the only page that requires the FastAPI documentation CDN.
        response.headers["Content-Security-Policy"] += (
            "; script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
            "style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; img-src 'self' data: https://fastapi.tiangolo.com"
        )
    return response


@app.exception_handler(sqlite3.Error)
@app.exception_handler(OSError)
async def unavailable(request, exc):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Local data unavailable. Run the catalog build and check local storage. Consult a supervisor before taking action."
        },
    )


@app.get("/")
def index():
    return FileResponse(PACKAGE / "static/index.html")


@app.get("/api/assets")
def assets():
    tools = service().tools
    return [
        {
            **tools.get_asset(key),
            "name": BOOKS[m].name,
            "version": BOOKS[m].version,
            "pages": BOOKS[m].pages,
        }
        for key, (m, _) in ASSETS.items()
    ]


@app.get("/api/assets/{asset_id}")
def asset(asset_id: str):
    if asset_id not in ASSETS:
        raise HTTPException(404)
    return service().tools.get_asset(asset_id)


@app.get("/api/assets/{asset_id}/history")
def history(
    asset_id: str,
    year: Annotated[int, Query(ge=1900, le=2100)] | None = None,
    code: Literal["", "-"] = "",
    limit: Annotated[int, Query(ge=1, le=500)] = 20,
):
    if asset_id not in ASSETS:
        raise HTTPException(404)
    rows = service().tools.get_work_order_history(asset_id, year=year, code=code, limit=limit)
    return [{k: v for k, v in r.items() if k != "notes"} for r in rows]


@app.get("/health")
def health():
    agent = service()
    agent.tools.get_asset(next(iter(ASSETS)))
    return {"status": "ready", "index": agent.tools.version, "model": agent.options.model}


@app.post("/api/ask")
def ask(request: Question):
    return service().ask(request.question, request.asset_id or "")


@app.get("/api/search")
def search(q: Annotated[str, Query(min_length=1, max_length=600)], model: str = ""):
    try:
        return service().tools.search_manuals(q, model)
    except ValueError as exc:
        raise HTTPException(422, "Invalid search parameters") from exc


@app.get("/manuals/{model}.pdf")
def manual(model: str):
    if model not in BOOKS:
        raise HTTPException(404)
    return FileResponse(MANUALS / f"{model}.pdf", media_type="application/pdf")


@app.get("/api/orders/{order_id}")
def order(order_id: str):
    with readonly(service().tools.path) as db:
        row = db.execute(
            """SELECT o.*, coalesce(group_concat(p.name,', '),'') parts FROM orders o
          LEFT JOIN order_parts op ON op.wo=o.id LEFT JOIN parts p ON p.id=op.part WHERE o.id=? GROUP BY o.id""",
            (order_id,),
        ).fetchone()
    if not row:
        raise HTTPException(404)
    return dict(row)


@app.get("/api/report")
def report():
    review = service().review
    assert review
    return review.report()


@app.get("/api/traces/{trace_id}")
def trace(trace_id: str):
    review = service().review
    assert review
    result = review.get(trace_id)
    if not result:
        raise HTTPException(404)
    return result


@app.post("/api/traces/{trace_id}/feedback")
def feedback(trace_id: str, request: Vote):
    review = service().review
    assert review
    if not review.get(trace_id):
        raise HTTPException(404)
    review.vote(trace_id, request.vote)
    return {"vote": request.vote}
