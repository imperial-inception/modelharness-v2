"""Smoke Test D: Local Ollama Structured JSON & Embedding Check (Non-Blocking)."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

try:
    import ollama
except ImportError:
    ollama = None  # type: ignore[assignment]


class ExtractedRequirementIntent(BaseModel):
    source: str
    verb: str
    target: str
    payload: str


PREFERRED_CHAT_MODELS = [
    "qwen2.5-coder:7b-instruct-q5_K_M",
    "gemma4:12b",
    "qwen3.5:9b-q8_0",
    "qwen2.5-coder:14b",
]


def _get_pulled_models() -> list[str]:
    if ollama is None:
        pytest.skip("SKIPPED (ollama Python package not installed)")
    try:
        resp = ollama.list()
    except Exception as exc:
        pytest.skip(f"SKIPPED (Ollama daemon not reachable: {exc})")

    models = getattr(resp, "models", None)
    if models is None and isinstance(resp, dict):
        models = resp.get("models", [])
    names: list[str] = []
    for m in models or []:
        name = getattr(m, "model", None) or (m.get("model") if isinstance(m, dict) else None) or (
            m.get("name") if isinstance(m, dict) else None
        )
        if name:
            names.append(name)
    return names


def test_ollama_structured_json_extraction() -> None:
    pulled = _get_pulled_models()
    if not pulled:
        pytest.skip("SKIPPED (No Ollama models pulled yet)")

    chosen = next((m for m in PREFERRED_CHAT_MODELS if m in pulled), pulled[0])
    prompt = (
        "Extract the system interaction from this requirement as JSON: "
        "'The FMC shall transmit a FailureAlert to the CAS.'"
    )
    response = ollama.chat(
        model=chosen,
        messages=[{"role": "user", "content": prompt}],
        format=ExtractedRequirementIntent.model_json_schema(),
        options={"temperature": 0},
    )
    content = response["message"]["content"]
    parsed = ExtractedRequirementIntent.model_validate_json(content)
    assert parsed.source.upper() == "FMC"
    assert parsed.target.upper() == "CAS"
    assert "alert" in parsed.payload.lower()
    print(f"Structured JSON extraction PASS via {chosen}: {parsed.model_dump_json()}")


def test_ollama_nomic_embed_text() -> None:
    pulled = _get_pulled_models()
    embed_model = next((m for m in pulled if m.startswith("nomic-embed-text")), None)
    if embed_model is None:
        pytest.skip(
            "SKIPPED (nomic-embed-text not pulled yet; run `ollama pull nomic-embed-text`)"
        )

    emb = ollama.embed(model=embed_model, input="The FMC shall transmit FailureAlert to CAS.")
    vectors = emb["embeddings"]
    assert len(vectors) == 1 and len(vectors[0]) > 0
    print(f"Embedding PASS via {embed_model}: dim={len(vectors[0])}")


if __name__ == "__main__":
    pulled_models = _get_pulled_models()
    print("Pulled models:", pulled_models)
    test_ollama_structured_json_extraction()
    if any(m.startswith("nomic-embed-text") for m in pulled_models):
        test_ollama_nomic_embed_text()
    else:
        print("Embedding sub-check: SKIPPED (nomic-embed-text not pulled yet)")
