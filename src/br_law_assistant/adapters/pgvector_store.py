"""ArticleStore adapter for PostgreSQL + pgvector (cosine distance)."""

from collections.abc import Sequence

import numpy as np
from pgvector.psycopg import register_vector
from psycopg import sql

from br_law_assistant.domain.models import Article, SearchHit


class PgVectorStore:
    def __init__(self, conn, dimensions: int, table: str = "articles"):
        self._conn = conn
        self._dimensions = dimensions
        self._table = sql.Identifier(table)

    def ensure_schema(self) -> None:
        self._conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self._conn)
        self._conn.execute(
            sql.SQL(
                "CREATE TABLE IF NOT EXISTS {} ("
                " ref text PRIMARY KEY, law_id text NOT NULL, number text NOT NULL,"
                " text text NOT NULL, source_url text NOT NULL, embedding vector({}) NOT NULL)"
            ).format(self._table, sql.Literal(self._dimensions))
        )

    def upsert(self, items: Sequence[tuple[Article, Sequence[float]]]) -> None:
        with self._conn.cursor() as cur:
            cur.executemany(
                sql.SQL(
                    "INSERT INTO {} (ref, law_id, number, text, source_url, embedding)"
                    " VALUES (%s, %s, %s, %s, %s, %s)"
                    " ON CONFLICT (ref) DO UPDATE SET law_id = EXCLUDED.law_id, number = EXCLUDED.number,"
                    " text = EXCLUDED.text, source_url = EXCLUDED.source_url, embedding = EXCLUDED.embedding"
                ).format(self._table),
                [
                    (a.ref, a.law_id, a.number, a.text, a.source_url, np.asarray(v, dtype=np.float32))
                    for a, v in items
                ],
            )

    def search(self, vector: Sequence[float], k: int, law_ids: Sequence[str] | None = None) -> list[SearchHit]:
        query = np.asarray(vector, dtype=np.float32)
        where = sql.SQL("WHERE law_id = ANY(%s)") if law_ids else sql.SQL("")
        params = (query, list(law_ids), query, k) if law_ids else (query, query, k)
        rows = self._conn.execute(
            sql.SQL(
                "SELECT law_id, number, text, source_url, 1 - (embedding <=> %s) AS score"
                " FROM {} {} ORDER BY embedding <=> %s LIMIT %s"
            ).format(self._table, where),
            params,
        ).fetchall()
        return [SearchHit(Article(law_id, number, text, url), float(score)) for law_id, number, text, url, score in rows]

    def count(self) -> int:
        return self._conn.execute(sql.SQL("SELECT count(*) FROM {}").format(self._table)).fetchone()[0]
