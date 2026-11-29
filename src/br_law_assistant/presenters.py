"""Shared, typed JSON shapes for every delivery adapter (HTTP API and MCP).

The types double as the MCP tools' output schema, so agents see the contract.
"""

from typing import TypedDict

from br_law_assistant.domain.models import Answer, SearchHit


class ArticleHit(TypedDict):
    ref: str
    law_id: str
    article: str
    score: float
    text: str
    source_url: str


class SearchResult(TypedDict):
    results: list[ArticleHit]


class Citation(TypedDict):
    ref: str
    source_url: str


class AnswerResult(TypedDict):
    answer: str
    refused: bool
    citations: list[Citation]


def present_hits(hits: list[SearchHit]) -> SearchResult:
    return {
        "results": [
            {
                "ref": h.article.ref,
                "law_id": h.article.law_id,
                "article": h.article.number,
                "score": round(h.score, 3),
                "text": h.article.text,
                "source_url": h.article.source_url,
            }
            for h in hits
        ]
    }


def present_answer(answer: Answer) -> AnswerResult:
    return {
        "answer": answer.text,
        "refused": answer.refused,
        "citations": [{"ref": a.ref, "source_url": a.source_url} for a in answer.citations],
    }
