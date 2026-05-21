from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from .config import CATEGORIES, COMPANIES, get_db_path
from .pipeline import refresh_month
from .storage import analytics_summary, export_csv, init_db, list_articles


app = FastAPI(
    title="Trend News AI API",
    description="API FastAPI pour les actualites IA du mois.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "database": str(get_db_path())}


@app.get("/companies")
def companies() -> dict[str, list[str]]:
    return {"companies": [company.name for company in COMPANIES]}


@app.get("/categories")
def categories() -> dict[str, tuple[str, ...]]:
    return {"categories": CATEGORIES}


@app.post("/refresh")
def refresh(month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$")) -> dict[str, object]:
    try:
        result = refresh_month(month)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "month": result.requested_month,
        "fetched": result.fetched,
        "processed": result.processed,
        "stored": result.stored,
        "errors": list(result.errors),
    }


@app.get("/news")
def news(
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    company: str | None = None,
    category: str | None = None,
    min_impact: int | None = Query(default=None, ge=0, le=100),
    limit: int = Query(default=200, ge=1, le=1000),
) -> dict[str, object]:
    try:
        articles = list_articles(
            month=month,
            company=company,
            category=category,
            min_impact=min_impact,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"count": len(articles), "articles": articles}


@app.get("/analytics/summary")
def summary(month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$")) -> dict[str, object]:
    try:
        return analytics_summary(month=month)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/export/news.csv")
def csv_export(month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$")) -> Response:
    try:
        csv_payload = export_csv(month=month)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(
        content=csv_payload,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=trend_news_ai.csv"},
    )

