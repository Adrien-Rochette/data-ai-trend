from __future__ import annotations

from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from .config import COMPANIES, HTTP_TIMEOUT_SECONDS, HTTP_USER_AGENT, CompanyConfig
from .schemas import RawArticle
from .utils import build_query_url, clean_text, parse_feed_datetime


GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"


def build_company_feed_url(
    company: CompanyConfig,
    start: datetime,
    end: datetime,
    locale: str = "en-US",
    region: str = "US",
) -> str:
    terms = " OR ".join(f'"{term}"' for term in company.query_terms)
    query = (
        f"({terms}) "
        '(AI OR "artificial intelligence" OR LLM OR "machine learning") '
        f"after:{start.date().isoformat()} before:{end.date().isoformat()}"
    )
    return build_query_url(
        GOOGLE_NEWS_RSS,
        {
            "q": query,
            "hl": locale,
            "gl": region,
            "ceid": f"{region}:{locale.split('-')[0]}",
        },
    )


def fetch_url(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": HTTP_USER_AGENT})
    with urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
        return response.read()


def _find_text(item: ET.Element, names: tuple[str, ...]) -> str:
    for name in names:
        value = item.findtext(name)
        if value:
            return clean_text(value)

    for child in item:
        local_name = child.tag.rsplit("}", 1)[-1]
        if local_name in names and child.text:
            return clean_text(child.text)
    return ""


def parse_rss(payload: bytes, query_company: str) -> list[RawArticle]:
    root = ET.fromstring(payload)
    articles: list[RawArticle] = []

    for item in root.findall(".//item"):
        title = _find_text(item, ("title",))
        url = _find_text(item, ("link", "guid"))
        published_raw = _find_text(item, ("pubDate", "published", "updated", "date"))
        summary = _find_text(item, ("description", "summary"))
        source = _find_text(item, ("source",)) or "Google News"

        if not title or not url:
            continue

        articles.append(
            RawArticle(
                title=title,
                url=url,
                source=source,
                published_at=parse_feed_datetime(published_raw),
                summary=summary,
                query_company=query_company,
            )
        )

    return articles


def fetch_company_articles(
    company: CompanyConfig,
    start: datetime,
    end: datetime,
) -> tuple[list[RawArticle], list[str]]:
    errors: list[str] = []
    url = build_company_feed_url(company, start, end)
    try:
        payload = fetch_url(url)
        return parse_rss(payload, query_company=company.name), errors
    except (HTTPError, URLError, TimeoutError, ET.ParseError) as exc:
        errors.append(f"{company.name}: {exc}")
        return [], errors


def fetch_month_articles(start: datetime, end: datetime) -> tuple[list[RawArticle], list[str]]:
    all_articles: list[RawArticle] = []
    errors: list[str] = []

    for company in COMPANIES:
        articles, company_errors = fetch_company_articles(company, start, end)
        all_articles.extend(articles)
        errors.extend(company_errors)

    return all_articles, errors

