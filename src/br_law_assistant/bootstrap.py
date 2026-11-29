"""Composition root: wires the real adapters into the core. Used by API, MCP and evals."""

import psycopg
from google import genai

from br_law_assistant.adapters.gemini_embedder import GeminiEmbedder
from br_law_assistant.adapters.gemini_generator import GeminiGenerator
from br_law_assistant.adapters.pgvector_store import PgVectorStore
from br_law_assistant.config import Settings
from br_law_assistant.domain.assistant import LawAssistant


def build_assistant(settings: Settings, conn: psycopg.Connection) -> LawAssistant:
    client = genai.Client(api_key=settings.gemini_api_key)
    store = PgVectorStore(conn, dimensions=settings.embedding_dimensions)
    store.ensure_schema()
    return LawAssistant(
        GeminiEmbedder(client, model=settings.embedding_model, dimensions=settings.embedding_dimensions),
        store,
        GeminiGenerator(client),
    )
