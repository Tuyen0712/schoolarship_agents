"""Wait and retry when the provider is overloaded (503) or rate limited (429).

Shared by every agent configuration. Only server-side failures are retried; a bad answer from
the model is a real result and must be scored, not silently asked again.
"""

import re
from time import sleep

from openai import APIConnectionError, APIStatusError, OpenAIError

TRANSIENT_STATUS = {408, 429, 500, 502, 503, 504}
MAX_WAIT = 180.0
# A longer wait suggested by the provider usually means a daily quota; waiting here is pointless.
GIVE_UP_WAIT = 600.0


def is_transient(exc: Exception) -> bool:
    if isinstance(exc, APIStatusError):
        return exc.status_code in TRANSIENT_STATUS
    return isinstance(exc, APIConnectionError)  # Includes APITimeoutError.


def suggested_wait(exc: Exception) -> float | None:
    """Seconds requested by the provider, from Retry-After or Gemini's retryDelay."""
    if not isinstance(exc, APIStatusError):
        return None
    header = exc.response.headers.get("retry-after", "")
    if re.fullmatch(r"\d+(?:\.\d+)?", header.strip()):
        return float(header)
    text = f"{exc.body} {exc}"
    match = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", text) or re.search(r"retry in (\d+(?:\.\d+)?)\s*s", text, re.IGNORECASE)
    return float(match[1]) if match else None


def call_with_retry(call, *, max_retries: int, base_wait: float, sleep_fn=sleep, log=print):
    """Run call(); on a transient failure wait 1x, 2x, 4x... base_wait, or longer if the provider asks."""
    for attempt in range(max_retries + 1):
        try:
            return call()
        except OpenAIError as exc:
            requested = suggested_wait(exc) or 0.0
            if not is_transient(exc) or attempt == max_retries or requested > GIVE_UP_WAIT:
                raise
            wait = max(requested + 1 if requested else 0.0, min(base_wait * 2 ** attempt, MAX_WAIT))
            reason = f"HTTP {exc.status_code}" if isinstance(exc, APIStatusError) else type(exc).__name__
            log(f"      {reason}: chờ {wait:.0f} giây rồi gọi lại ({attempt + 1}/{max_retries})")
            sleep_fn(wait)


def is_infrastructure_call(call: dict) -> bool:
    """A request refused or lost before the model answered. A bad answer still has HTTP 200."""
    return call["status"] != "succeeded" and call.get("http_status") != 200


def is_infrastructure_failure(entry: dict) -> bool:
    """True when a document has no result because of the server, not because of the model."""
    if entry["status"] == "succeeded":
        return False
    calls = entry.get("metrics", {}).get("api_calls") or []
    return bool(calls) and is_infrastructure_call(calls[-1])
