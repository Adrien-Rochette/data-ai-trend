from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "news.db"


def get_db_path() -> Path:
    return Path(os.getenv("TREND_NEWS_DB_PATH", str(DEFAULT_DB_PATH))).resolve()


HTTP_TIMEOUT_SECONDS = int(os.getenv("TREND_NEWS_HTTP_TIMEOUT", "15"))
HTTP_USER_AGENT = os.getenv(
    "TREND_NEWS_USER_AGENT",
    "trend-news-ai/1.0 (+https://localhost)",
)


@dataclass(frozen=True)
class CompanyConfig:
    name: str
    aliases: tuple[str, ...]
    query_terms: tuple[str, ...]


COMPANIES: tuple[CompanyConfig, ...] = (
    CompanyConfig(
        name="OpenAI",
        aliases=("openai", "chatgpt", "gpt-4", "gpt-5", "sora"),
        query_terms=("OpenAI", "ChatGPT", "GPT"),
    ),
    CompanyConfig(
        name="Google",
        aliases=("google", "deepmind", "gemini", "alphabet", "google ai"),
        query_terms=("Google AI", "DeepMind", "Gemini"),
    ),
    CompanyConfig(
        name="Meta",
        aliases=("meta", "facebook ai", "llama", "meta ai"),
        query_terms=("Meta AI", "Llama", "Facebook AI"),
    ),
    CompanyConfig(
        name="Anthropic",
        aliases=("anthropic", "claude"),
        query_terms=("Anthropic", "Claude AI"),
    ),
    CompanyConfig(
        name="Microsoft",
        aliases=("microsoft", "copilot", "azure ai", "github copilot"),
        query_terms=("Microsoft AI", "Copilot", "Azure AI"),
    ),
    CompanyConfig(
        name="NVIDIA",
        aliases=("nvidia", "nvda", "cuda", "blackwell", "dgx"),
        query_terms=("NVIDIA AI", "NVIDIA GPU", "Blackwell AI"),
    ),
    CompanyConfig(
        name="Amazon",
        aliases=("amazon", "aws", "bedrock", "amazon q"),
        query_terms=("Amazon AI", "AWS Bedrock", "Amazon Q"),
    ),
    CompanyConfig(
        name="Mistral AI",
        aliases=("mistral ai", "mistral", "le chat"),
        query_terms=("Mistral AI", "Le Chat AI"),
    ),
)


CATEGORIES = (
    "model_release",
    "product",
    "business",
    "regulation",
    "infrastructure",
    "research",
    "safety",
    "other",
)

