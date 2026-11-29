import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_ANTHROPIC_MODEL = "claude-haiku-4-5-20251001"
DEFAULT_TIMEOUT_SECONDS = 20.0


@dataclass(frozen=True)
class LLMConfig:
    provider: Literal["anthropic", "fixture"]
    api_key: str | None
    model: str
    timeout_seconds: float


class LLMProviderError(Exception):
    def __init__(self, failure_type: str, message: str) -> None:
        super().__init__(message)
        self.failure_type = failure_type
        self.message = message


def load_llm_config() -> LLMConfig:
    raw_provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    api_key = (os.getenv("ANTHROPIC_API_KEY") or os.getenv("LLM_API_KEY") or "").strip() or None
    model = (os.getenv("LLM_MODEL") or DEFAULT_ANTHROPIC_MODEL).strip() or DEFAULT_ANTHROPIC_MODEL
    try:
        timeout = max(2.0, min(60.0, float(os.getenv("LLM_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS)))
    except ValueError:
        timeout = DEFAULT_TIMEOUT_SECONDS

    if raw_provider == "fixture":
        provider: Literal["anthropic", "fixture"] = "fixture"
    elif raw_provider == "anthropic" or api_key is not None:
        provider = "anthropic"
    else:
        provider = "fixture"

    return LLMConfig(
        provider=provider,
        api_key=api_key,
        model=model,
        timeout_seconds=timeout,
    )


def _strip_json_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def call_anthropic_json(
    *,
    system_prompt: str,
    user_prompt: str,
    config: LLMConfig,
    max_tokens: int = 1200,
) -> dict[str, Any]:
    """Call Anthropic Messages API expecting a single strict JSON object."""
    if not config.api_key:
        raise LLMProviderError(
            "API_KEY_MISSING",
            "Chave ANTHROPIC_API_KEY não configurada no ambiente.",
        )

    body = json.dumps(
        {
            "model": config.model,
            "max_tokens": max_tokens,
            "temperature": 0,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        ANTHROPIC_API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": config.api_key,
            "anthropic-version": ANTHROPIC_VERSION,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=config.timeout_seconds) as response:
            raw_response = response.read().decode("utf-8")
    except TimeoutError as exc:
        raise LLMProviderError("PROVIDER_TIMEOUT", "Tempo limite excedido na API Anthropic.") from exc
    except urllib.error.HTTPError as exc:
        raise LLMProviderError(
            f"PROVIDER_HTTP_{exc.code}",
            f"API Anthropic retornou HTTP {exc.code}.",
        ) from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise LLMProviderError(
                "PROVIDER_TIMEOUT", "Tempo limite excedido na API Anthropic."
            ) from exc
        raise LLMProviderError(
            "PROVIDER_UNREACHABLE", "Não foi possível conectar à API Anthropic."
        ) from exc

    try:
        envelope = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise LLMProviderError("INVALID_PROVIDER_JSON", "Envelope JSON inválido da API.") from exc

    content_blocks = envelope.get("content")
    if not isinstance(content_blocks, list):
        raise LLMProviderError("INVALID_PROVIDER_RESPONSE", "Resposta sem blocos de conteúdo.")

    text_parts = [
        block.get("text", "")
        for block in content_blocks
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
    ]
    combined = _strip_json_fences("\n".join(text_parts))
    if not combined:
        raise LLMProviderError("EMPTY_PROVIDER_RESPONSE", "Resposta vazia do modelo.")

    try:
        parsed = json.loads(combined)
    except json.JSONDecodeError as exc:
        raise LLMProviderError("INVALID_JSON", "O modelo não retornou JSON válido.") from exc

    if not isinstance(parsed, dict):
        raise LLMProviderError("INVALID_SCHEMA", "A saída JSON do modelo precisa ser um objeto.")

    return parsed
