"""HTTP API and, when built, the chat UI. Run with: uvicorn br_law_assistant.api:app"""

from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from br_law_assistant.domain.assistant import LawAssistant
from br_law_assistant.presenters import AnswerResult, SearchResult, present_answer, present_hits

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
LawId = Literal["lgpd", "lai", "marco-civil"]
DEFAULT_STATIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class QuestionIn(BaseModel):
    question: Question
    laws: list[LawId] | None = None  # restrict retrieval to these laws


def create_app(assistant_provider: Callable[[], LawAssistant], static_dir: Path | None = None) -> FastAPI:
    app = FastAPI(
        title="br-data-law-assistant",
        description="Grounded Q&A over LGPD, LAI and Marco Civil da Internet, with citations.",
    )
    router = APIRouter()

    @router.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @router.post("/search")
    def search(body: QuestionIn) -> SearchResult:
        return present_hits(assistant_provider().retrieve(body.question, body.laws))

    @router.post("/ask")
    def ask(body: QuestionIn) -> AnswerResult:
        return present_answer(assistant_provider().ask(body.question, body.laws))

    # Same routes at the root (documented curl examples) and under /api (the UI).
    app.include_router(router)
    app.include_router(router, prefix="/api")
    if static_dir is not None and (static_dir / "index.html").exists():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="ui")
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

    app = create_app(lambda: state["assistant"], static_dir=DEFAULT_STATIC_DIR)
    app.router.lifespan_context = lifespan
    return app


# Settings and the database are only touched at startup (lifespan), so importing is cheap.
app = _production_app()
