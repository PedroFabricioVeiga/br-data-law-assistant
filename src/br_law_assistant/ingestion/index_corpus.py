"""Embed data/articles.jsonl and load it into pgvector.

Usage: python -m br_law_assistant.ingestion.index_corpus [articles_path]
"""

import json
import sys
from pathlib import Path

import psycopg
from google import genai

from br_law_assistant.adapters.gemini_embedder import GeminiEmbedder
from br_law_assistant.adapters.pgvector_store import PgVectorStore
from br_law_assistant.config import load_settings
from br_law_assistant.domain.models import Article
from br_law_assistant.domain.ports import ArticleStore, Embedder


def load_articles(path: Path) -> list[Article]:
    with path.open(encoding="utf-8") as fh:
        return [Article(**json.loads(line)) for line in fh if line.strip()]


def index(articles: list[Article], embedder: Embedder, store: ArticleStore) -> int:
    vectors = embedder.embed_documents([a.text for a in articles])
    store.upsert(list(zip(articles, vectors, strict=True)))
    return len(articles)


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/articles.jsonl")
    settings = load_settings()
    embedder = GeminiEmbedder(
        genai.Client(api_key=settings.gemini_api_key),
        model=settings.embedding_model,
        dimensions=settings.embedding_dimensions,
    )
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        store = PgVectorStore(conn, dimensions=settings.embedding_dimensions)
        store.ensure_schema()
        count = index(load_articles(path), embedder, store)
        print(f"Indexed {count} articles; store now holds {store.count()}.")


if __name__ == "__main__":
    main()
