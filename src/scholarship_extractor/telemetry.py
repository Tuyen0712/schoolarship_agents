"""Runtime measurements; never record prompts, response content or credentials."""

from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def token_count(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def normalize_usage(usage) -> dict:
    usage = usage if isinstance(usage, dict) else {}
    output_details = usage.get("output_tokens_details") or usage.get("completion_tokens_details") or {}
    input_details = usage.get("input_tokens_details") or usage.get("prompt_tokens_details") or {}
    return {
        "input_tokens": token_count(usage.get("input_tokens", usage.get("prompt_tokens"))),
        "output_tokens": token_count(usage.get("output_tokens", usage.get("completion_tokens"))),
        "total_tokens": token_count(usage.get("total_tokens")),
        "cached_input_tokens": token_count(input_details.get("cached_tokens")) if isinstance(input_details, dict) else None,
        "reasoning_tokens": token_count(output_details.get("reasoning_tokens")) if isinstance(output_details, dict) else None,
    }


def capture_http(event: dict, response) -> None:
    event["http_status"] = response.status_code
    for key in ("x-request-id", "x-goog-request-id", "request-id", "x-groq-request-id"):
        if response.headers.get(key):
            event["request_id"] = response.headers[key]
            break
    try:
        body = response.json()
    except (ValueError, UnicodeError):
        return
    if not isinstance(body, dict):
        return
    if isinstance(body.get("id"), str):
        event["response_id"] = body["id"]
    event["tokens"] = normalize_usage(body.get("usage"))


class RunMetrics:
    def __init__(self):
        self.run_id = str(uuid4())
        self.started_at = utc_now()
        self._started = perf_counter()
        self.calls: list[dict] = []
        self.stage_seconds: dict[str, float] = {}

    def begin_call(self, provider: str, model: str, endpoint: str) -> dict:
        event = {
            "attempt": len(self.calls) + 1, "provider": provider, "model": model,
            "endpoint": endpoint, "started_at": utc_now(), "finished_at": None,
            "duration_seconds": None, "status": "started", "http_status": None,
            "request_id": None, "response_id": None, "tokens": normalize_usage(None),
            "error_type": None,
        }
        self.calls.append(event)
        return event

    def snapshot(self, status: str, error_type: str | None = None) -> dict:
        # Missing provider usage stays null; never claim zero tokens for unknown usage.
        totals = {}
        for key in ("input_tokens", "output_tokens", "total_tokens"):
            values = [call["tokens"][key] for call in self.calls]
            totals[key] = sum(values) if values and all(value is not None for value in values) else None
        return {
            "run_id": self.run_id, "status": status, "error_type": error_type,
            "started_at": self.started_at, "finished_at": utc_now(),
            "duration_seconds": round(perf_counter() - self._started, 6),
            "timing_scope": "pipeline processing; excludes writing output files",
            "stage_seconds": dict(self.stage_seconds),
            "llm_calls": len(self.calls),
            "call_count_scope": "SDK requests attempted with retries disabled; not a billing count",
            "token_totals": totals, "api_calls": [dict(call) for call in self.calls],
        }
