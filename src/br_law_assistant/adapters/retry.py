"""Shared retry for Gemini free-tier rate limits (HTTP 429)."""

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")

# Free-tier quotas are per minute; waits grow until the window resets.
RETRY_WAITS_SECONDS = (15, 30, 60, 60, 60)


def with_rate_limit_retry(
    call: Callable[[], T],
    sleep: Callable[[float], None],
    max_retries: int = len(RETRY_WAITS_SECONDS),
) -> T:
    for attempt in range(max_retries + 1):
        try:
            return call()
        except Exception as exc:
            if getattr(exc, "code", None) != 429 or attempt == max_retries:
                raise
            sleep(RETRY_WAITS_SECONDS[min(attempt, len(RETRY_WAITS_SECONDS) - 1)])
    raise AssertionError("unreachable")
