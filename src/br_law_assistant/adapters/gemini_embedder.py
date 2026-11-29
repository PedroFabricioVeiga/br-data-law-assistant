"""Embedder adapter for the Gemini API (google-genai SDK)."""

import time
from collections.abc import Callable, Sequence

from google.genai import types

DEFAULT_MODEL = "gemini-embedding-001"
DEFAULT_DIMENSIONS = 768
# Free tier allows 100 embed requests per minute; waits grow until the window resets.
RETRY_WAITS_SECONDS = (15, 30, 60, 60, 60)


class GeminiEmbedder:
    def __init__(
        self,
        client,
        model: str = DEFAULT_MODEL,
        dimensions: int = DEFAULT_DIMENSIONS,
        batch_size: int = 50,
        sleep: Callable[[float], None] = time.sleep,
        max_retries: int = len(RETRY_WAITS_SECONDS),
    ):
        self._client = client
        self._model = model
        self._dimensions = dimensions
        self._batch_size = batch_size
        self._sleep = sleep
        self._max_retries = max_retries

    def _embed(self, texts: Sequence[str], task_type: str) -> list[list[float]]:
        for attempt in range(self._max_retries + 1):
            try:
                return self._call(texts, task_type)
            except Exception as exc:
                if getattr(exc, "code", None) != 429 or attempt == self._max_retries:
                    raise
                self._sleep(RETRY_WAITS_SECONDS[min(attempt, len(RETRY_WAITS_SECONDS) - 1)])
        raise AssertionError("unreachable")

    def _call(self, texts: Sequence[str], task_type: str) -> list[list[float]]:
        response = self._client.models.embed_content(
            model=self._model,
            contents=list(texts),
            config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=self._dimensions),
        )
        return [list(e.values) for e in response.embeddings]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            vectors.extend(self._embed(texts[start : start + self._batch_size], "RETRIEVAL_DOCUMENT"))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]
