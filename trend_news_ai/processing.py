from __future__ import annotations

from datetime import datetime, timezone
import re

from .config import CATEGORIES, COMPANIES
from .schemas import Article, RawArticle
from .utils import normalize_for_match, stable_hash


CATEGORY_RULES: dict[str, tuple[str, ...]] = {
    "model_release": (
        "model",
        "gpt",
        "gemini",
        "claude",
        "llama",
        "reasoning",
        "multimodal",
        "frontier",
    ),
    "product": (
        "launch",
        "app",
        "assistant",
        "agent",
        "copilot",
        "chatbot",
        "workspace",
        "search",
        "developer",
    ),
    "business": (
        "funding",
        "valuation",
        "revenue",
        "partnership",
        "deal",
        "acquisition",
        "investment",
        "customers",
    ),
    "regulation": (
        "regulation",
        "lawsuit",
        "copyright",
        "privacy",
        "antitrust",
        "eu ai act",
        "investigation",
        "ban",
    ),
    "infrastructure": (
        "gpu",
        "chip",
        "datacenter",
        "data center",
        "cloud",
        "compute",
        "blackwell",
        "training cluster",
    ),
    "research": (
        "research",
        "paper",
        "benchmark",
        "dataset",
        "open source",
        "science",
        "lab",
    ),
    "safety": (
        "safety",
        "alignment",
        "risk",
        "secure",
        "responsible ai",
        "eval",
        "guardrail",
    ),
}

CATEGORY_PRIORITY = {
    "regulation": 7,
    "business": 6,
    "infrastructure": 5,
    "model_release": 4,
    "product": 3,
    "safety": 2,
    "research": 1,
}

KEYWORD_BANK = tuple(
    sorted(
        {
            keyword
            for keywords in CATEGORY_RULES.values()
            for keyword in keywords
        }
        | {
            "ai",
            "llm",
            "generative ai",
            "enterprise",
            "open source",
            "robotics",
            "voice",
            "video",
            "image",
        }
    )
)

POSITIVE_WORDS = {
    "advance",
    "breakthrough",
    "growth",
    "improve",
    "improved",
    "launch",
    "leader",
    "new",
    "partnership",
    "profit",
    "record",
    "release",
    "surge",
    "upgrade",
}

NEGATIVE_WORDS = {
    "ban",
    "concern",
    "criticism",
    "delay",
    "drop",
    "fine",
    "investigation",
    "lawsuit",
    "loss",
    "risk",
    "scrutiny",
    "warning",
}


def detect_company(raw: RawArticle) -> str:
    text = normalize_for_match(" ".join((raw.title, raw.summary, raw.source)))
    matches: list[tuple[int, str]] = []
    for company in COMPANIES:
        score = sum(1 for alias in company.aliases if alias in text)
        if score:
            matches.append((score, company.name))

    if matches:
        matches.sort(reverse=True)
        return matches[0][1]
    return raw.query_company or "Unknown"


def extract_keywords(text: str) -> tuple[str, ...]:
    normalized = normalize_for_match(text)
    found = [keyword for keyword in KEYWORD_BANK if keyword in normalized]
    return tuple(found[:12])


def classify_category(text: str) -> str:
    normalized = normalize_for_match(text)
    scores = {
        category: sum(1 for keyword in keywords if keyword in normalized)
        for category, keywords in CATEGORY_RULES.items()
    }
    category, score = max(
        scores.items(),
        key=lambda item: (item[1], CATEGORY_PRIORITY.get(item[0], 0)),
    )
    if score == 0 or category not in CATEGORIES:
        return "other"
    return category


def score_sentiment(text: str) -> tuple[str, float]:
    tokens = set(re.findall(r"[a-z][a-z0-9-]+", normalize_for_match(text)))
    positive = len(tokens & POSITIVE_WORDS)
    negative = len(tokens & NEGATIVE_WORDS)
    total = max(positive + negative, 1)
    score = round((positive - negative) / total, 3)

    if score >= 0.25:
        return "positive", score
    if score <= -0.25:
        return "negative", score
    return "neutral", score


def score_impact(
    text: str,
    category: str,
    sentiment: str,
    published_at: datetime | None,
    now: datetime,
) -> int:
    normalized = normalize_for_match(text)
    score = 35

    category_bonus = {
        "model_release": 25,
        "infrastructure": 18,
        "business": 15,
        "regulation": 15,
        "product": 12,
        "safety": 10,
        "research": 8,
        "other": 0,
    }
    score += category_bonus.get(category, 0)

    high_impact_terms = (
        "billion",
        "million",
        "frontier",
        "launch",
        "release",
        "lawsuit",
        "partnership",
        "acquisition",
        "open source",
        "breakthrough",
        "chip",
        "datacenter",
    )
    score += min(sum(6 for term in high_impact_terms if term in normalized), 24)

    if sentiment == "negative":
        score += 5

    if published_at:
        article_date = published_at.astimezone(timezone.utc)
        age_days = max((now - article_date).days, 0)
        if age_days <= 7:
            score += 10
        elif age_days <= 14:
            score += 5

    return max(0, min(score, 100))


def process_article(raw: RawArticle, now: datetime | None = None) -> Article:
    current_time = now or datetime.now(timezone.utc)
    body = " ".join((raw.title, raw.summary))
    company = detect_company(raw)
    category = classify_category(body)
    sentiment, sentiment_score = score_sentiment(body)
    keywords = extract_keywords(body)
    impact_score = score_impact(body, category, sentiment, raw.published_at, current_time)

    return Article(
        content_hash=stable_hash(raw.title),
        title=raw.title,
        url=raw.url,
        source=raw.source,
        published_at=raw.published_at,
        retrieved_at=current_time,
        company=company,
        summary=raw.summary,
        category=category,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
        impact_score=impact_score,
        keywords=keywords,
    )


def process_articles(raw_articles: list[RawArticle], now: datetime | None = None) -> list[Article]:
    seen: set[str] = set()
    processed: list[Article] = []
    current_time = now or datetime.now(timezone.utc)

    for raw in raw_articles:
        article = process_article(raw, now=current_time)
        if article.content_hash in seen:
            continue
        seen.add(article.content_hash)
        processed.append(article)

    return processed
