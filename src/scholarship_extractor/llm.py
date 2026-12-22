"""Provider configuration and a single-request Structured Outputs adapter."""

from dataclasses import dataclass, field
import os
import re
from time import perf_counter
from typing import TypeVar

from openai import OpenAI, APIStatusError, APIConnectionError, APITimeoutError
from pydantic import BaseModel
from .telemetry import RunMetrics, capture_http, utc_now


@dataclass(frozen=True)
class Provider:
    base_url: str
    key_env: str
    model_env: str
    default_model: str = ""


PROVIDERS = {
    "gemini": Provider("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "GEMINI_MODEL", "gemini-3.5-flash-lite"),
    "openai": Provider("https://api.openai.com/v1", "OPENAI_API_KEY", "OPENAI_MODEL"),
    "groq": Provider("https://api.groq.com/openai/v1", "GROQ_API_KEY", "GROQ_MODEL"),
    "mistral": Provider("https://api.mistral.ai/v1", "MISTRAL_API_KEY", "MISTRAL_MODEL"),
}


class LLMError(ValueError):
    """Configuration or structured response cannot be used."""


def describe_api_error(exc: Exception, *, provider: str, model: str, api_key: str = "") -> str:
    """Show useful server diagnostics without dumping headers or credentials."""
    details = [f"provider={provider}", f"model={model}", type(exc).__name__]
    if isinstance(exc, APIStatusError):
        details.append(f"HTTP {exc.status_code}")
        body = exc.body
        if isinstance(body, dict):
            error = body.get("error", body)
            if isinstance(error, dict):
                for key in ("status", "code", "message"):
                    value = error.get(key)
                    if isinstance(value, (str, int)):
                        details.append(f"{key}={value}")
        if exc.request_id:
            details.append(f"request_id={exc.request_id}")
        if exc.status_code >= 500:
            details.append("Server-side failure; no automatic retry was made. Retry this command later if the service is temporarily unavailable.")
        elif exc.status_code == 429:
            details.append("Check provider quota/rate limits before running again.")
        elif exc.status_code in (401, 403):
            details.append("Check the selected provider's API key and account permissions.")
        elif exc.status_code == 404:
            details.append("Check the model ID and whether this account has access.")
    elif isinstance(exc, APITimeoutError):
        details.append("Request timed out; no automatic retry was made.")
    elif isinstance(exc, APIConnectionError):
        details.append("Could not connect; check network, proxy and firewall.")
    message = " | ".join(details)
    secrets = [api_key, *(os.getenv(spec.key_env, "") for spec in PROVIDERS.values())]
    for secret in sorted((value for value in secrets if value), key=len, reverse=True):
        message = message.replace(secret, "[REDACTED]")
    message = re.sub(r"(?i)(bearer\s+|[?&]key=)[^\s&]+", r"\1[REDACTED]", message)
    message = re.sub(r"AIza[\w-]{15,}|sk-[\w-]{15,}|gsk_[\w-]{15,}", "[REDACTED]", message)
    return " ".join(message.split())[:2000]


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    model: str
    api_key: str = field(repr=False)
    base_url: str

    def create_client(self) -> OpenAI:
        return OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=180.0, max_retries=0)


def resolve_settings(provider: str | None = None, model: str | None = None) -> LLMSettings:
    name = (provider or os.getenv("LLM_PROVIDER", "gemini")).strip().lower()
    if name not in PROVIDERS:
        raise LLMError(f"Unknown provider; choose one of: {', '.join(PROVIDERS)}")
    spec = PROVIDERS[name]
    selected_model = (model or os.getenv(spec.model_env) or spec.default_model).strip()
    if not selected_model:
        raise LLMError(f"Set {spec.model_env} or pass --model (must support Structured Outputs)")
    key = os.getenv(spec.key_env, "").strip()
    if not key:
        raise LLMError(f"Set {spec.key_env} in .env or your environment; a project ID is not an API key")
    if name == "gemini" and key.startswith("gen-lang-client-"):
        raise LLMError("GEMINI_API_KEY contains a Google project ID. Put it in GOOGLE_CLOUD_PROJECT and supply an API key from Google AI Studio")
    return LLMSettings(name, selected_model, key, spec.base_url)


T = TypeVar("T", bound=BaseModel)


def parse_structured(
    *, client: OpenAI, provider: str, model: str, messages: list[dict],
    schema: type[T], max_output_tokens: int, metrics: RunMetrics | None = None,
) -> T:
    """Use each provider's supported endpoint, with no fallback or retry request."""
    if provider not in PROVIDERS:
        raise LLMError("Unsupported LLM provider")
    single_request_client = client.with_options(max_retries=0)
    metrics = metrics if metrics is not None else RunMetrics()
    endpoint = "responses" if provider == "openai" else "chat/completions"
    event = metrics.begin_call(provider, model, endpoint)
    started = perf_counter()
    try:
        if provider == "openai":
            raw = single_request_client.responses.with_raw_response.parse(
                model=model, input=messages, text_format=schema,
                max_output_tokens=max_output_tokens, store=False,
            )
            capture_http(event, raw.http_response)
            response = raw.parse()
            if response.status != "completed":
                raise LLMError(f"Extraction did not complete: {response.status}")
            for item in response.output:
                if item.type == "message" and any(part.type == "refusal" for part in item.content):
                    raise LLMError("LLM refused extraction")
            parsed = response.output_parsed
        else:
            raw = single_request_client.chat.completions.with_raw_response.parse(
                model=model, messages=messages, response_format=schema,
                max_tokens=max_output_tokens,
            )
            capture_http(event, raw.http_response)
            completion = raw.parse()
            if len(completion.choices) != 1:
                raise LLMError("Expected exactly one completion choice")
            choice = completion.choices[0]
            if choice.finish_reason != "stop":
                raise LLMError(f"Extraction did not complete: {choice.finish_reason}")
            if choice.message.refusal:
                raise LLMError("LLM refused extraction")
            parsed = choice.message.parsed
        if parsed is None:
            raise LLMError("No parsed extraction returned")
        event["status"] = "succeeded"
        return parsed
    except Exception as exc:
        event["status"] = "failed"
        event["error_type"] = type(exc).__name__
        if isinstance(exc, APIStatusError):
            capture_http(event, exc.response)
        raise
    finally:
        event["finished_at"] = utc_now()
        event["duration_seconds"] = round(perf_counter() - started, 6)
