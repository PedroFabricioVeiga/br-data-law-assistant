"""Ports: what the core needs from the outside world. Adapters implement them."""

from collections.abc import Sequence
from typing import Protocol

from br_law_assistant.domain.models import Article, SearchHit


class Embedder(Protocol):
    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class ArticleStore(Protocol):
    def upsert(self, items: Sequence[tuple[Article, Sequence[float]]]) -> None: ...

    def search(
        self, vector: Sequence[float], k: int, law_ids: Sequence[str] | None = None
    ) -> list[SearchHit]: ...

    def count(self) -> int: ...


class Generator(Protocol):
    def generate(self, system: str, prompt: str) -> str: ...
