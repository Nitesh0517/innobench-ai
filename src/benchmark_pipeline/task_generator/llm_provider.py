"""Provider-independent LLM abstraction with retries, timeouts, and Pydantic validation."""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from abc import ABC
from abc import abstractmethod
from typing import TypeVar

from pydantic import BaseModel
from pydantic import ValidationError

from benchmark_pipeline.task_generator.models import LLMGenerationMetadata
from benchmark_pipeline.task_generator.models import ProviderAvailability

logger = logging.getLogger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)


class LLMProviderError(RuntimeError):
    """Base error for LLM provider failures."""


class MissingAPIKeyError(LLMProviderError):
    """Raised when a requested live LLM provider has no configured API key env var."""


class MalformedLLMResponseError(LLMProviderError):
    """Raised when an LLM returns invalid JSON or schema-noncompliant data."""


class LLMTransientError(LLMProviderError):
    """Raised on transient network, timeout, or rate-limit errors eligible for retry."""


def detect_available_providers() -> ProviderAvailability:
    """Inspect environment variables (without reading/logging values) for API key presence."""
    checked = {
        "GEMINI_API_KEY": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
        "GOOGLE_API_KEY": bool(os.environ.get("GOOGLE_API_KEY", "").strip()),
        "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
        "ANTHROPIC_API_KEY": bool(os.environ.get("ANTHROPIC_API_KEY", "").strip()),
    }
    return ProviderAvailability(
        gemini=checked["GEMINI_API_KEY"] or checked["GOOGLE_API_KEY"],
        openai=checked["OPENAI_API_KEY"],
        anthropic=checked["ANTHROPIC_API_KEY"],
        env_vars_checked=checked,
    )


def _strip_json_fences(raw_text: str) -> str:
    """Strip optional markdown ```json fences around JSON responses."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


class LLMProvider(ABC):
    """Abstract base class for structured JSON generation across LLM providers."""

    provider_name: str = "base"

    def __init__(
        self,
        model: str,
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        backoff_seconds: float = 1.0,
    ) -> None:
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds

    @abstractmethod
    def _invoke_raw(self, prompt: str, response_schema: type[TModel]) -> str:
        """Perform a single provider API call returning raw text (expected JSON)."""

    @property
    def mode_label(self) -> str:
        """Return whether calls hit a live API or deterministic sample fixture."""
        return "live_api"

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[TModel],
    ) -> tuple[TModel, LLMGenerationMetadata]:
        """Call provider with retries/timeouts and validate JSON response via Pydantic."""
        last_error: Exception | None = None
        started = time.perf_counter()
        attempts = 0

        for attempt in range(1, self.max_retries + 2):
            attempts = attempt
            try:
                raw_text = self._invoke_raw(prompt, response_schema)
                cleaned = _strip_json_fences(raw_text)
                payload = json.loads(cleaned)
                parsed = response_schema.model_validate(payload)
                elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
                meta = LLMGenerationMetadata(
                    provider=self.provider_name,
                    model=self.model,
                    mode=self.mode_label,  # type: ignore[arg-type]
                    attempts=attempts,
                    latency_ms=elapsed_ms,
                    timeout_seconds=self.timeout_seconds,
                    response_validated=True,
                )
                logger.info(
                    "LLM structured generation succeeded",
                    extra={
                        "provider": self.provider_name,
                        "model": self.model,
                        "mode": self.mode_label,
                        "attempts": attempts,
                        "latency_ms": elapsed_ms,
                    },
                )
                return parsed, meta
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = MalformedLLMResponseError(
                    f"{self.provider_name} ({self.model}) returned malformed structured JSON: {exc}"
                )
                logger.warning(
                    "Malformed LLM response on attempt %d: %s",
                    attempt,
                    exc,
                )
                # Malformed responses are generally non-transient unless retrying once
                if attempt > self.max_retries:
                    raise last_error from exc
            except LLMTransientError as exc:
                last_error = exc
                logger.warning(
                    "Transient error from %s on attempt %d: %s",
                    self.provider_name,
                    attempt,
                    exc,
                )
                if attempt > self.max_retries:
                    raise
                time.sleep(self.backoff_seconds * (2 ** (attempt - 1)))
            except MissingAPIKeyError:
                raise
            except Exception as exc:
                last_error = LLMProviderError(
                    f"{self.provider_name} ({self.model}) request failed: {exc}"
                )
                logger.error(
                    "Unrecoverable error from %s (%s): %s",
                    self.provider_name,
                    self.model,
                    exc,
                )
                raise last_error from exc

        assert last_error is not None
        raise last_error


class GeminiProvider(LLMProvider):
    """Google Gemini API provider using google-genai SDK and GEMINI_API_KEY/GOOGLE_API_KEY."""

    provider_name = "gemini"

    def __init__(
        self,
        model: str = "gemini-2.5-flash",
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        backoff_seconds: float = 1.0,
    ) -> None:
        super().__init__(model, timeout_seconds, max_retries, backoff_seconds)
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key or not api_key.strip():
            raise MissingAPIKeyError(
                "Missing GEMINI_API_KEY or GOOGLE_API_KEY environment variable for GeminiProvider."
            )
        self._api_key = api_key.strip()

    def _invoke_raw(self, prompt: str, response_schema: type[TModel]) -> str:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise LLMProviderError("google-genai package is not installed") from exc

        client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=int(self.timeout_seconds * 1000)),
        )
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.2,
                ),
            )
        except TimeoutError as exc:
            raise LLMTransientError(f"Gemini request timed out: {exc}") from exc
        except Exception as exc:
            msg = str(exc).lower()
            if any(tok in msg for tok in ("429", "503", "500", "timeout", "unavailable")):
                raise LLMTransientError(str(exc)) from exc
            raise

        if not getattr(response, "text", None):
            raise MalformedLLMResponseError("Gemini returned an empty response body.")
        return str(response.text)


class OpenAIProvider(LLMProvider):
    """OpenAI API provider using openai SDK and OPENAI_API_KEY."""

    provider_name = "openai"

    def __init__(
        self,
        model: str = "gpt-4.1-mini",
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        backoff_seconds: float = 1.0,
    ) -> None:
        super().__init__(model, timeout_seconds, max_retries, backoff_seconds)
        api_key = os.environ.get("OPENAI_API_KEY", "")
        if not api_key.strip():
            raise MissingAPIKeyError(
                "Missing OPENAI_API_KEY environment variable for OpenAIProvider."
            )
        self._api_key = api_key.strip()

    def _invoke_raw(self, prompt: str, response_schema: type[TModel]) -> str:
        try:
            from openai import APIConnectionError
            from openai import APITimeoutError
            from openai import OpenAI
            from openai import RateLimitError
        except ImportError as exc:
            raise LLMProviderError("openai package is not installed") from exc

        client = OpenAI(api_key=self._api_key, timeout=self.timeout_seconds)
        try:
            completion = client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a senior Python architect. Respond ONLY with valid JSON "
                            f"matching schema {response_schema.__name__}."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
        except (APITimeoutError, APIConnectionError, RateLimitError) as exc:
            raise LLMTransientError(f"OpenAI transient error: {exc}") from exc

        content = completion.choices[0].message.content
        if not content:
            raise MalformedLLMResponseError("OpenAI returned empty message content.")
        return content


class AnthropicProvider(LLMProvider):
    """Anthropic Messages API provider reading ANTHROPIC_API_KEY via HTTPS."""

    provider_name = "anthropic"

    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        backoff_seconds: float = 1.0,
    ) -> None:
        super().__init__(model, timeout_seconds, max_retries, backoff_seconds)
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key.strip():
            raise MissingAPIKeyError(
                "Missing ANTHROPIC_API_KEY environment variable for AnthropicProvider."
            )
        self._api_key = api_key.strip()

    def _invoke_raw(self, prompt: str, response_schema: type[TModel]) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "max_tokens": 8192,
                "temperature": 0.2,
                "system": (
                    "Respond ONLY with valid JSON matching schema "
                    f"{response_schema.__name__}."
                ),
                "messages": [{"role": "user", "content": prompt}],
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url="https://api.anthropic.com/v1/messages",
            data=payload,
            method="POST",
            headers={
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in {429, 500, 502, 503, 529}:
                raise LLMTransientError(f"Anthropic HTTP {exc.code}: {exc.reason}") from exc
            raise LLMProviderError(f"Anthropic HTTP {exc.code}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise LLMTransientError(f"Anthropic network/timeout error: {exc}") from exc

        blocks = body.get("content", [])
        text_parts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
        combined = "\n".join(p for p in text_parts if p).strip()
        if not combined:
            raise MalformedLLMResponseError("Anthropic returned no text content blocks.")
        return combined


class FixtureLLMProvider(LLMProvider):
    """Deterministic fixture provider used when external API keys are absent or in tests."""

    provider_name = "fixture"

    def __init__(
        self,
        raw_response: str,
        model: str = "validated-sample-fixture-v1",
        timeout_seconds: float = 10.0,
        max_retries: int = 0,
    ) -> None:
        super().__init__(
            model=model,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            backoff_seconds=0.0,
        )
        self._raw_response = raw_response

    @property
    def mode_label(self) -> str:
        return "sample_fixture"

    def _invoke_raw(self, prompt: str, response_schema: type[TModel]) -> str:
        return self._raw_response


def create_live_provider(
    provider_name: str,
    model: str | None = None,
    timeout_seconds: float = 60.0,
    max_retries: int = 2,
) -> LLMProvider:
    """Instantiate a live LLMProvider by name using environment credentials."""
    normalized = provider_name.strip().lower()
    if normalized == "gemini":
        return GeminiProvider(
            model=model or "gemini-2.5-flash",
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )
    if normalized == "openai":
        return OpenAIProvider(
            model=model or "gpt-4.1-mini",
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )
    if normalized == "anthropic":
        return AnthropicProvider(
            model=model or "claude-sonnet-4-20250514",
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )
    raise ValueError(
        f"Unsupported live provider {provider_name!r}. Choose one of: gemini, openai, anthropic."
    )
