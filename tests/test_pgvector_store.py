"""Integration tests against the docker-compose database. Skipped when it is not running."""

import os

import psycopg
import pytest

from br_law_assistant.adapters.pgvector_store import PgVectorStore
from br_law_assistant.domain.models import Article

DSN = os.environ.get("TEST_DATABASE_URL", "postgresql://lawbot:lawbot@localhost:5433/lawbot")
TABLE = "articles_test"


@pytest.fixture
def store():
    try:
        conn = psycopg.connect(DSN, autocommit=True, connect_timeout=2)
    except psycopg.OperationalError:
        pytest.skip("database not running (docker compose up -d)")
    store = PgVectorStore(conn, dimensions=3, table=TABLE)
    store.ensure_schema()
    yield store
    conn.execute(f"DROP TABLE IF EXISTS {TABLE}")
    conn.close()


def art(law, number, text="t"):
    return Article(law_id=law, number=number, text=text, source_url=f"https://x/{law}#art{number}")


def test_search_returns_nearest_articles_first(store):
    store.upsert([(art("lgpd", "1"), [1, 0, 0]), (art("lgpd", "2"), [0, 1, 0]), (art("lai", "1"), [0.9, 0.1, 0])])
    hits = store.search([1, 0, 0], k=2)
    assert [h.article.ref for h in hits] == ["lgpd:art-1", "lai:art-1"]
    assert hits[0].score == pytest.approx(1.0)
    assert hits[0].score > hits[1].score


def test_upsert_replaces_existing_article(store):
    store.upsert([(art("lgpd", "1", "old"), [1, 0, 0])])
    store.upsert([(art("lgpd", "1", "new"), [1, 0, 0])])
    hits = store.search([1, 0, 0], k=5)
    assert [(h.article.ref, h.article.text) for h in hits] == [("lgpd:art-1", "new")]


def test_count(store):
    store.upsert([(art("lgpd", "1"), [1, 0, 0]), (art("lgpd", "2"), [0, 1, 0])])
    assert store.count() == 2


def test_search_can_be_limited_to_some_laws(store):
    store.upsert([(art("lgpd", "1"), [1, 0, 0]), (art("lai", "1"), [0.9, 0.1, 0]), (art("marco-civil", "1"), [0.8, 0.2, 0])])
    hits = store.search([1, 0, 0], k=5, law_ids=["lai", "marco-civil"])
    assert [h.article.ref for h in hits] == ["lai:art-1", "marco-civil:art-1"]
