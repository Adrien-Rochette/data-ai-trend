# Trend News AI

Projet Python data pour suivre les actualites IA du mois chez les grandes
entreprises: OpenAI, Google, Meta, Anthropic, Microsoft, NVIDIA, Amazon et
Mistral AI.

Le projet applique une logique d'ingenieur data:

- ingestion de flux RSS Google News par entreprise;
- normalisation dans un schema commun;
- detection entreprise, categorie, sentiment, mots-cles et score d'impact;
- deduplication par hash de contenu;
- stockage SQLite;
- exposition via FastAPI;
- exploration via Streamlit.

## Installation

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si `py` n'est pas disponible, installe Python 3.10+ depuis python.org puis
relance les commandes.

## Lancer l'API

```powershell
.\scripts\run_api.ps1
```

API locale: <http://127.0.0.1:8010>

Documentation interactive: <http://127.0.0.1:8010/docs>

## Lancer le dashboard

Dans un deuxieme terminal:

```powershell
.\scripts\run_dashboard.ps1
```

Dashboard local: <http://127.0.0.1:8510>

## Premier chargement de donnees

Depuis l'API:

```powershell
Invoke-RestMethod -Method Post "http://127.0.0.1:8010/refresh"
```

Ou depuis Python:

```powershell
python -m trend_news_ai.cli refresh
```

Le mois courant est utilise par defaut. Pour un mois precis:

```powershell
python -m trend_news_ai.cli refresh --month 2026-05
```

## Endpoints principaux

- `GET /health`
- `GET /companies`
- `POST /refresh?month=YYYY-MM`
- `GET /news?month=YYYY-MM&company=OpenAI`
- `GET /analytics/summary?month=YYYY-MM`
- `GET /export/news.csv?month=YYYY-MM`

Les scripts utilisent les ports `8010` et `8510` pour eviter les conflits avec
d'autres services locaux qui prennent souvent `8000` ou `8501`.

## Structure

```text
trend_news_ai/
  api.py              FastAPI
  cli.py              commandes data
  config.py           entreprises et sources
  ingestion.py        recuperation RSS
  pipeline.py         orchestration ETL
  processing.py       nettoyage et enrichissement
  schemas.py          modeles de donnees
  storage.py          SQLite
  utils.py            dates, texte, hash
dashboard/
  streamlit_app.py    interface utilisateur
tests/
  test_processing.py
```

## Notes data

Les flux Google News RSS changent avec le temps et peuvent renvoyer des
resultats differents selon la langue, la zone et la disponibilite reseau. Le
pipeline garde donc une trace de `retrieved_at` et stocke les donnees localement
pour rendre les analyses reproductibles apres ingestion.
