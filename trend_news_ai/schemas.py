from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class RawArticle:
    title: str
    url: str
    source: str
    published_at: datetime | None
    summary: str = ""
    query_company: str | None = None


@dataclass(frozen=True)
class Article:
    content_hash: str
    title: str
    url: str
    source: str
    published_at: datetime | None
    retrieved_at: datetime
    company: str
    summary: str
    category: str
    sentiment: str
    sentiment_score: float
    impact_score: int
    keywords: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class RefreshResult:
    requested_month: str
    fetched: int
    processed: int
    stored: int
    errors: tuple[str, ...] = ()

