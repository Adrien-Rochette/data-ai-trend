from __future__ import annotations

from pathlib import Path

from .ingestion import fetch_month_articles
from .processing import process_articles
from .schemas import RefreshResult
from .storage import delete_articles_window, upsert_articles
from .utils import month_window


def refresh_month(month: str | None = None, db_path: Path | None = None) -> RefreshResult:
    requested_month, start, end = month_window(month)
    raw_articles, errors = fetch_month_articles(start, end)
    processed_articles = process_articles(raw_articles)
    stored_count = 0
    if processed_articles:
        delete_articles_window(start, end, db_path=db_path)
        stored_count = upsert_articles(processed_articles, db_path=db_path)

    return RefreshResult(
        requested_month=requested_month,
        fetched=len(raw_articles),
        processed=len(processed_articles),
        stored=stored_count,
        errors=tuple(errors),
    )
