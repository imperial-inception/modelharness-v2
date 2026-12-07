"""ModelHarness v2 — Dual-Provider Bounded Layer 1 AI Adapter (Ollama + Enterprise OpenAI-Compat).

Strictly obeys Architectural Guardrails #1 and #9:
- Used ONLY inside Layer 1 to extract structured Pydantic v2 JSON (`IntentBundle` claims).
- Reads `.env` (`LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBEDDING_MODEL`).
- Enforces `temperature=0`, strict JSON schema validation, and explicit rejection of any
  response attempting to emit raw SysML v2 textual syntax.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)

OLLAMA_FALLBACK_MODELS: tuple[str, ...] = (
    "qwen2.5-coder:14b",
    "gemma4:12b",
    "qwen2.5-coder:7b-instruct-q5_K_M",
)

# Guard against any raw SysML v2 code emission by an LLM (Architectural Guardrail #1)
RAW_SYSML_LEAK_RE = re.compile(
    r"\b(?:package\s+\w+\s*\{|part\s+def\s+\w+|port\s+def\s+\w+|assert\s+constraint\s+\w+|"
    r"satisfy\s+\w+\s+by\s+\w+|#derivation\s+connection|metadata\s+def\s+\w+)\b",
    re.IGNORECASE,
)


class SysMLBoundaryViolationError(ValueError):
    """Raised if an LLM attempts to emit raw SysML v2 syntax instead of strict JSON."""


@dataclass(frozen=True)
class LLMConfig:
    provider: str = "ollama"  # "ollama" | "openai_compat"
    base_url: str = "http://localhost:11434"
    api_key: str = ""
    model: str = "qwen2.5-coder:14b"
    embedding_model: str = ""

    @classmethod
    def from_env(cls, env_path: str | None = None) -> LLMConfig:
        load_dotenv(dotenv_path=env_path, override=False)
        return cls(
            provider=os.getenv("LLM_PROVIDER", "ollama").strip().lower() or "ollama",
            base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434").strip() or "http://localhost:11434",
            api_key=os.getenv("LLM_API_KEY", "").strip(),
            model=os.getenv("LLM_MODEL", "qwen2.5-coder:14b").strip() or "qwen2.5-coder:14b",
            embedding_model=os.getenv("EMBEDDING_MODEL", "").strip(),
        )


def assert_no_raw_sysml(raw_text: str) -> None:
    """Reject any LLM output containing raw SysML v2 syntax."""
    match = RAW_SYSML_LEAK_RE.search(raw_text)
    if match:
        raise SysMLBoundaryViolationError(
            f"Strict AI Boundary violation: LLM attempted to emit raw SysML syntax ({match.group(0)!r})."
        )


class DualProviderLLMAdapter:
    """Unified structured-JSON client for local Ollama and Enterprise OpenAI-compatible APIs."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig.from_env()
        self.last_model_used: str = self.config.model

    def _resolve_ollama_model(self) -> str:
        import ollama

        client = ollama.Client(host=self.config.base_url) if self.config.base_url else ollama
        try:
            resp = client.list()
            models = getattr(resp, "models", None) or (resp.get("models", []) if isinstance(resp, dict) else [])
            pulled: list[str] = []
            for m in models:
                name = getattr(m, "model", None) or (m.get("model") if isinstance(m, dict) else None) or (
                    m.get("name") if isinstance(m, dict) else None
                )
                if name:
                    pulled.append(str(name))
        except Exception:
            return self.config.model

        if self.config.model in pulled:
            return self.config.model
        for cand in OLLAMA_FALLBACK_MODELS:
            if cand in pulled:
                return cand
        return pulled[0] if pulled else self.config.model

    def _chat_ollama(self, system_prompt: str, user_prompt: str, schema: dict[str, object]) -> str:
        import ollama

        chosen = self._resolve_ollama_model()
        self.last_model_used = chosen
        client = ollama.Client(host=self.config.base_url) if self.config.base_url else ollama
        resp = client.chat(
            model=chosen,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            format=schema,
            options={"temperature": 0},
        )
        if isinstance(resp, dict):
            return str(resp["message"]["content"])
        return str(resp.message.content)

    def _chat_openai_compat(self, system_prompt: str, user_prompt: str, schema: dict[str, object]) -> str:
        from openai import OpenAI

        client = OpenAI(
            base_url=self.config.base_url,
            api_key=self.config.api_key or "not-needed",
        )
        self.last_model_used = self.config.model
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            resp = client.chat.completions.create(
                model=self.config.model,
                messages=messages,  # type: ignore[arg-type]
                temperature=0,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "intent_extraction",
                        "schema": schema,
                        "strict": False,
                    },
                },  # type: ignore[arg-type]
            )
        except Exception:
            # Fallback for enterprise OpenAI-compatible gateways that only support json_object
            resp = client.chat.completions.create(
                model=self.config.model,
                messages=messages,  # type: ignore[arg-type]
                temperature=0,
                response_format={"type": "json_object"},  # type: ignore[arg-type]
            )
        content = resp.choices[0].message.content
        return str(content or "")

    def extract_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[TModel],
    ) -> TModel:
        """Invoke the configured LLM provider and return a strictly validated Pydantic model."""
        schema = response_model.model_json_schema()
        if self.config.provider == "ollama":
            raw_content = self._chat_ollama(system_prompt, user_prompt, schema)
        elif self.config.provider == "openai_compat":
            raw_content = self._chat_openai_compat(system_prompt, user_prompt, schema)
        else:
            raise ValueError(
                f"Unsupported LLM_PROVIDER={self.config.provider!r}; expected 'ollama' or 'openai_compat'."
            )

        assert_no_raw_sysml(raw_content)
        return response_model.model_validate_json(raw_content)
