from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st


API_URL = os.getenv("TREND_NEWS_API_URL", "http://127.0.0.1:8010").rstrip("/")


def api_request(path: str, method: str = "GET", params: dict[str, object] | None = None) -> dict:
    url = f"{API_URL}{path}"
    if params:
        clean_params = {key: value for key, value in params.items() if value not in (None, "", [])}
        if clean_params:
            url = f"{url}?{urlencode(clean_params)}"

    request = Request(url, method=method)
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def current_month() -> str:
    now = datetime.now(timezone.utc)
    return f"{now.year:04d}-{now.month:02d}"


st.set_page_config(page_title="Trend News AI", page_icon="AI", layout="wide")
st.title("Trend News AI")

with st.sidebar:
    st.header("Filtres")
    month = st.text_input("Mois", value=current_month(), help="Format YYYY-MM")

    try:
        companies_payload = api_request("/companies")
        companies = companies_payload.get("companies", [])
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        companies = []

    company = st.selectbox("Entreprise", ["Toutes"] + companies)
    min_impact = st.slider("Impact minimum", min_value=0, max_value=100, value=0, step=5)
    refresh_clicked = st.button("Rafraichir les news", type="primary")

if refresh_clicked:
    with st.spinner("Ingestion et transformation en cours..."):
        try:
            result = api_request("/refresh", method="POST", params={"month": month})
            st.success(
                f"{result['processed']} articles traites pour {result['month']} "
                f"({result['stored']} ecritures SQLite)."
            )
            if result.get("errors"):
                st.warning("; ".join(result["errors"]))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            st.error(f"API indisponible: {exc}")

try:
    selected_company = None if company == "Toutes" else company
    news_payload = api_request(
        "/news",
        params={"month": month, "company": selected_company, "min_impact": min_impact, "limit": 500},
    )
    summary = api_request("/analytics/summary", params={"month": month})
except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
    st.error(f"Impossible de joindre l'API FastAPI sur {API_URL}: {exc}")
    st.stop()

articles = news_payload.get("articles", [])
df = pd.DataFrame(articles)

metric_cols = st.columns(4)
metric_cols[0].metric("Articles", summary.get("total_articles", 0))
metric_cols[1].metric("Impact moyen", summary.get("average_impact_score", 0))
metric_cols[2].metric("Entreprises", len(summary.get("by_company", {})))
metric_cols[3].metric("Resultats filtres", len(df))

if df.empty:
    st.info("Aucune donnee pour ce filtre. Lancez un rafraichissement.")
    st.stop()

chart_cols = st.columns(3)

with chart_cols[0]:
    st.subheader("Articles par entreprise")
    company_counts = df["company"].value_counts().rename_axis("company").reset_index(name="articles")
    st.bar_chart(company_counts, x="company", y="articles", height=260)

with chart_cols[1]:
    st.subheader("Categories")
    category_counts = df["category"].value_counts().rename_axis("category").reset_index(name="articles")
    st.bar_chart(category_counts, x="category", y="articles", height=260)

with chart_cols[2]:
    st.subheader("Sentiment")
    sentiment_counts = df["sentiment"].value_counts().rename_axis("sentiment").reset_index(name="articles")
    st.bar_chart(sentiment_counts, x="sentiment", y="articles", height=260)

st.subheader("News prioritaires")
display_columns = [
    "published_at",
    "company",
    "impact_score",
    "category",
    "sentiment",
    "source",
    "title",
    "url",
]
st.dataframe(
    df[display_columns].sort_values(["impact_score", "published_at"], ascending=[False, False]),
    use_container_width=True,
    hide_index=True,
    column_config={
        "url": st.column_config.LinkColumn("Lien"),
        "impact_score": st.column_config.ProgressColumn("Impact", min_value=0, max_value=100),
    },
)

st.subheader("Top 10 impact")
for article in summary.get("top_articles", []):
    with st.expander(f"{article['company']} | {article['impact_score']} | {article['title']}"):
        st.write(article.get("summary") or "Pas de resume disponible.")
        st.write(f"Source: {article['source']}")
        st.link_button("Ouvrir l'article", article["url"])
