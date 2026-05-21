from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import csv
import io
import json
import sqlite3
from pathlib import Path
from typing import Iterator

from .config import get_db_path
from .schemas import Article
from .utils import iso_or_none, month_window


SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_hash TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    source TEXT NOT NULL,
    published_at TEXT,
    retrieved_at TEXT NOT NULL,
    company TEXT NOT NULL,
    summary TEXT NOT NULL,
    category TEXT NOT NULL,
    sentiment TEXT NOT NULL,
    sentiment_score REAL NOT NULL,
    impact_score INTEGER NOT NULL,
    keywords TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_articles_company ON articles(company);
CREATE INDEX IF NOT EXISTS idx_articles_published_at ON articles(published_at);
CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category);
"""


@contextmanager
def connect(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()


def init_db(db_path: Path | None = None) -> None:
    with connect(db_path) as connection:
        connection.executescript(SCHEMA)
        connection.commit()


def _article_to_record(article: Article) -> tuple[object, ...]:
    return (
        article.content_hash,
        article.title,
        article.url,
        article.source,
        iso_or_none(article.published_at),
        iso_or_none(article.retrieved_at),
        article.company,
        article.summary,
        article.category,
        article.sentiment,
        article.sentiment_score,
        article.impact_score,
        json.dumps(list(article.keywords), ensure_ascii=True),
    )


def upsert_articles(articles: list[Article], db_path: Path | None = None) -> int:
    if not articles:
        return 0
    init_db(db_path)
    sql = """
    INSERT INTO articles (
        content_hash, title, url, source, published_at, retrieved_at, company,
        summary, category, sentiment, sentiment_score, impact_score, keywords
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(content_hash) DO UPDATE SET
        title=excluded.title,
        url=excluded.url,
        source=excluded.source,
        published_at=excluded.published_at,
        retrieved_at=excluded.retrieved_at,
        company=excluded.company,
        summary=excluded.summary,
        category=excluded.category,
        sentiment=excluded.sentiment,
        sentiment_score=excluded.sentiment_score,
        impact_score=excluded.impact_score,
        keywords=excluded.keywords
    """
    with connect(db_path) as connection:
        connection.executemany(sql, [_article_to_record(article) for article in articles])
        connection.commit()
        return connection.total_changes


def delete_articles_window(
    start: datetime,
    end: datetime,
    db_path: Path | None = None,
) -> int:
    init_db(db_path)
    with connect(db_path) as connection:
        cursor = connection.execute(
            "DELETE FROM articles WHERE published_at >= ? AND published_at < ?",
            (start.isoformat(), end.isoformat()),
        )
        connection.commit()
        return cursor.rowcount


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def row_to_dict(row: sqlite3.Row) -> dict[str, object]:
    published_at = _parse_dt(row["published_at"])
    retrieved_at = _parse_dt(row["retrieved_at"])
    return {
        "id": row["id"],
        "content_hash": row["content_hash"],
        "title": row["title"],
        "url": row["url"],
        "source": row["source"],
        "published_at": iso_or_none(published_at),
        "retrieved_at": iso_or_none(retrieved_at),
        "company": row["company"],
        "summary": row["summary"],
        "category": row["category"],
        "sentiment": row["sentiment"],
        "sentiment_score": row["sentiment_score"],
        "impact_score": row["impact_score"],
        "keywords": json.loads(row["keywords"]),
    }


def list_articles(
    month: str | None = None,
    company: str | None = None,
    category: str | None = None,
    min_impact: int | None = None,
    limit: int = 200,
    db_path: Path | None = None,
) -> list[dict[str, object]]:
    init_db(db_path)
    _, start, end = month_window(month)
    filters = ["published_at >= ?", "published_at < ?"]
    params: list[object] = [start.isoformat(), end.isoformat()]

    if company:
        filters.append("company = ?")
        params.append(company)
    if category:
        filters.append("category = ?")
        params.append(category)
    if min_impact is not None:
        filters.append("impact_score >= ?")
        params.append(min_impact)

    params.append(limit)
    sql = f"""
    SELECT *
    FROM articles
    WHERE {' AND '.join(filters)}
    ORDER BY impact_score DESC, published_at DESC
    LIMIT ?
    """
    with connect(db_path) as connection:
        rows = connection.execute(sql, params).fetchall()
    return [row_to_dict(row) for row in rows]


def analytics_summary(month: str | None = None, db_path: Path | None = None) -> dict[str, object]:
    articles = list_articles(month=month, limit=1000, db_path=db_path)
    by_company: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_sentiment: dict[str, int] = {}

    for article in articles:
        by_company[str(article["company"])] = by_company.get(str(article["company"]), 0) + 1
        by_category[str(article["category"])] = by_category.get(str(article["category"]), 0) + 1
        by_sentiment[str(article["sentiment"])] = by_sentiment.get(str(article["sentiment"]), 0) + 1

    top_articles = sorted(
        articles,
        key=lambda item: int(item["impact_score"]),
        reverse=True,
    )[:10]
    avg_impact = (
        round(sum(int(article["impact_score"]) for article in articles) / len(articles), 2)
        if articles
        else 0
    )

    requested_month, _, _ = month_window(month)
    return {
        "month": requested_month,
        "total_articles": len(articles),
        "average_impact_score": avg_impact,
        "by_company": by_company,
        "by_category": by_category,
        "by_sentiment": by_sentiment,
        "top_articles": top_articles,
    }


def export_csv(month: str | None = None, db_path: Path | None = None) -> str:
    articles = list_articles(month=month, limit=5000, db_path=db_path)
    output = io.StringIO()
    if not articles:
        return ""

    fieldnames = [
        "published_at",
        "company",
        "title",
        "source",
        "category",
        "sentiment",
        "impact_score",
        "keywords",
        "url",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for article in articles:
        writer.writerow(
            {
                "published_at": article["published_at"],
                "company": article["company"],
                "title": article["title"],
                "source": article["source"],
                "category": article["category"],
                "sentiment": article["sentiment"],
                "impact_score": article["impact_score"],
                "keywords": ", ".join(article["keywords"]),
                "url": article["url"],
            }
        )
    return output.getvalue()
