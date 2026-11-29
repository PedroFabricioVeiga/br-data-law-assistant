"""Generator adapter for the Gemini API. Temperature 0 for reproducible answers."""

import time
from collections.abc import Callable

from google.genai import types

from br_law_assistant.adapters.retry import with_rate_limit_retry

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class GeminiGenerator:
    def __init__(self, client, model: str = DEFAULT_MODEL, sleep: Callable[[float], None] = time.sleep):
        self._client = client
        self._model = model
        self._sleep = sleep

    def generate(self, system: str, prompt: str) -> str:
        def call() -> str:
            response = self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.0),
            )
            return response.text or ""

        return with_rate_limit_retry(call, self._sleep)
