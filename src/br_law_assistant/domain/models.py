"""Domain entities. No framework or I/O imports here."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Law:
    id: str
    name: str
    number: str
    url: str


@dataclass(frozen=True)
class Article:
    law_id: str
    number: str
    text: str
    source_url: str

    @property
    def ref(self) -> str:
        """Stable identifier used in citations and evals, e.g. 'lgpd:art-7'."""
        return f"{self.law_id}:art-{self.number}"


@dataclass(frozen=True)
class SearchHit:
    article: Article
    score: float


@dataclass(frozen=True)
class Answer:
    text: str
    citations: tuple[Article, ...]
    refused: bool
