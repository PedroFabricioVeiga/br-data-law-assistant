"""HTTP API. Run with: uvicorn br_law_assistant.api:app"""

from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI
from pydantic import BaseModel, StringConstraints

from br_law_assistant.domain.assistant import LawAssistant

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class QuestionIn(BaseModel):
    question: Question


def create_app(assistant_provider: Callable[[], LawAssistant]) -> FastAPI:
    app = FastAPI(
        title="br-data-law-assistant",
        description="Grounded Q&A over LGPD, LAI and Marco Civil da Internet, with citations.",
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/search")
    def search(body: QuestionIn) -> dict:
        hits = assistant_provider().retrieve(body.question)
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

    @app.post("/ask")
    def ask(body: QuestionIn) -> dict:
        answer = assistant_provider().ask(body.question)
        return {
            "answer": answer.text,
            "refused": answer.refused,
            "citations": [{"ref": a.ref, "source_url": a.source_url} for a in answer.citations],
        }

    return app


def _production_app() -> FastAPI:
    import psycopg

    from br_law_assistant.bootstrap import build_assistant
    from br_law_assistant.config import load_settings

    state: dict = {}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        settings = load_settings()
        with psycopg.connect(settings.database_url, autocommit=True) as conn:
            state["assistant"] = build_assistant(settings, conn)
            yield

    app = create_app(lambda: state["assistant"])
    app.router.lifespan_context = lifespan
    return app


# Settings and the database are only touched at startup (lifespan), so importing is cheap.
app = _production_app()
