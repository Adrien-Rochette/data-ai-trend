from __future__ import annotations

from datetime import datetime, timezone

from trend_news_ai.processing import classify_category, process_article, score_sentiment
from trend_news_ai.schemas import RawArticle
from trend_news_ai.utils import month_window, normalize_for_match, stable_hash


def test_month_window_parses_month() -> None:
    label, start, end = month_window("2026-05")

    assert label == "2026-05"
    assert start.isoformat() == "2026-05-01T00:00:00+00:00"
    assert end.isoformat() == "2026-06-01T00:00:00+00:00"


def test_processing_detects_company_and_category() -> None:
    raw = RawArticle(
        title="OpenAI launches a new reasoning model for developers",
        url="https://example.com/openai-model",
        source="Example",
        published_at=datetime(2026, 5, 10, tzinfo=timezone.utc),
        summary="The release improves coding agents and multimodal workflows.",
        query_company="OpenAI",
    )

    article = process_article(raw, now=datetime(2026, 5, 15, tzinfo=timezone.utc))

    assert article.company == "OpenAI"
    assert article.category == "model_release"
    assert article.sentiment == "positive"
    assert article.impact_score >= 70
    assert "model" in article.keywords


def test_sentiment_handles_negative_regulation_news() -> None:
    sentiment, score = score_sentiment("AI company faces lawsuit and scrutiny over privacy risk")

    assert sentiment == "negative"
    assert score < 0


def test_normalized_hash_is_stable() -> None:
    first = stable_hash("OpenAI", "New GPT model!")
    second = stable_hash("openai", "New    GPT model")

    assert first == second


def test_category_falls_back_to_other() -> None:
    assert classify_category("Quarterly office renovation update") == "other"
    assert normalize_for_match("OpenAI: GPT-5!") == "openai gpt 5"

