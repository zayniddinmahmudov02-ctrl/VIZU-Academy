"""Free-provider failover for every text AI job of the site (not only AI Ustoz).

Gemini stays the first choice. When it fails (invalid / exhausted key, quota, outage) the callers below pass the same prompt to the free
OpenAI-compatible providers whose key setting is filled, in the order of `FREE_PROVIDERS`; the first usable answer wins:
`lesson_skills.ai_evaluation.call_gemini_json`, `mock_exam.ai_service._call_gemini` (text-only parts), `vizu_multilevel.schreiben_evaluation_service._call_json`
and the AI Ustoz chain (`ai_teacher.service`). Keys are settings (`GROQ_API_KEY`, ...), never in code; errors only carry the provider label and the
error kind (HTTP code / exception name), never a URL or a key. Nothing is configured -> `configured()` is empty and callers re-raise the Gemini error.
"""

import json
import re
import time
import urllib.error
import urllib.request

from app.core.config import settings
from app.core.logging.logger import logger
from app.services.mock_exam.ai_service import AIServiceError, _extract_json

# (label, base URL, key setting, model setting): tried in this order
FREE_PROVIDERS = (
    ("groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", "GROQ_MODEL"),
    ("cerebras", "https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "CEREBRAS_MODEL"),
    ("openrouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "OPENROUTER_MODEL"),
    ("mistral", "https://api.mistral.ai/v1", "MISTRAL_API_KEY", "MISTRAL_MODEL"),
    ("github-models", "https://models.github.ai/inference", "GITHUB_MODELS_TOKEN", "GITHUB_MODELS_MODEL"),
    ("nvidia", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "NVIDIA_MODEL"),
    ("sambanova", "https://api.sambanova.ai/v1", "SAMBANOVA_API_KEY", "SAMBANOVA_MODEL"),
)

SYSTEM_PROMPT = "You are a careful German language examiner and teacher. Follow the instructions of the user exactly and answer in exactly the format they ask for. If JSON is requested, reply with one JSON object only."
CALL_TIMEOUT = 60  # seconds per provider call
BUDGET_SECONDS = 150  # no further provider is tried after this (the callers run in worker threads)
_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


def configured() -> list[tuple[str, str, str, str]]:
    """[(label, base URL, key, model)] of the providers whose key and model settings are filled, in order."""
    chain = []
    for label, base, key_name, model_name in FREE_PROVIDERS:
        key, model = getattr(settings, key_name, ""), getattr(settings, model_name, "")
        if key and model:
            chain.append((label, base, key, model))
    return chain


def _post(base: str, key: str, model: str, prompt: str) -> str:
    body = {"model": model, "temperature": 0, "max_tokens": 4000,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]}
    headers = {"Content-Type": "application/json", "User-Agent": "vizu-ai-failover/1.0", "Authorization": f"Bearer {key}"}
    request = urllib.request.Request(f"{base.rstrip('/')}/chat/completions", data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=CALL_TIMEOUT) as response:
            text = json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as exc:
        raise AIServiceError(f"HTTP {exc.code}") from None
    except (urllib.error.URLError, KeyError, IndexError, TypeError, ValueError, TimeoutError) as exc:
        raise AIServiceError(type(exc).__name__) from None
    if not isinstance(text, str) or not text.strip():
        raise AIServiceError("empty answer")
    return _THINK.sub("", text).strip()


def _first(prompt: str, parse) -> tuple[object, str]:
    chain = configured()
    if not chain:
        raise AIServiceError("no free AI provider configured")
    failures: list[str] = []
    started = time.monotonic()
    for label, base, key, model in chain:
        if failures and time.monotonic() - started > BUDGET_SECONDS:
            failures.append("budget")
            break
        try:
            return parse(_post(base, key, model, prompt)), f"{label}:{model}"
        except AIServiceError as exc:
            failures.append(f"{label}:{str(exc)[:60]}")
        except Exception as exc:  # a provider must never break the caller's own error handling
            failures.append(f"{label}:{type(exc).__name__}")
    logger.warning("free AI providers failed: %s", ", ".join(failures))
    raise AIServiceError("free providers failed: " + ", ".join(failures))


def chat_text(prompt: str) -> tuple[str, str]:
    """(answer text, "label:model") from the first free provider that answers; AIServiceError when none is configured or all fail."""
    return _first(prompt, lambda text: text)  # type: ignore[return-value]


def chat_json(prompt: str) -> tuple[dict, str]:
    """(JSON object, "label:model"): a provider whose answer holds no JSON object counts as failed and the next one is tried."""
    return _first(prompt, _extract_json)  # type: ignore[return-value]


def fallback_json(prompt: str, gemini_error: Exception) -> tuple[dict, str]:
    """Used by the callers when Gemini failed: the free answer, or the original error (plus the providers' errors when some are configured)."""
    if not configured():
        raise gemini_error
    try:
        return chat_json(prompt)
    except AIServiceError as exc:
        raise AIServiceError(f"{gemini_error} | {exc}") from None
