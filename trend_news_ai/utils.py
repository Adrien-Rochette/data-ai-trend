from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
import hashlib
import re
from urllib.parse import urlencode


HTML_TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")
PUNCT_RE = re.compile(r"[^a-z0-9 ]+")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = unescape(value)
    text = HTML_TAG_RE.sub(" ", text)
    text = SPACE_RE.sub(" ", text)
    return text.strip()


def normalize_for_match(value: str) -> str:
    text = clean_text(value).lower()
    text = PUNCT_RE.sub(" ", text)
    return SPACE_RE.sub(" ", text).strip()


def stable_hash(*parts: str) -> str:
    payload = "||".join(normalize_for_match(part) for part in parts if part)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_feed_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, IndexError, OverflowError):
        pass

    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value, fmt)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            continue
    return None


def month_window(month: str | None = None) -> tuple[str, datetime, datetime]:
    now = datetime.now(timezone.utc)
    if month:
        try:
            year, month_number = (int(part) for part in month.split("-", 1))
        except ValueError as exc:
            raise ValueError("month must use YYYY-MM format") from exc
    else:
        year, month_number = now.year, now.month

    if not 1 <= month_number <= 12:
        raise ValueError("month must use YYYY-MM format")

    start = datetime(year, month_number, 1, tzinfo=timezone.utc)
    if month_number == 12:
        end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        end = datetime(year, month_number + 1, 1, tzinfo=timezone.utc)
    return f"{year:04d}-{month_number:02d}", start, end


def iso_or_none(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat()


def build_query_url(base_url: str, params: dict[str, str]) -> str:
    return f"{base_url}?{urlencode(params)}"

