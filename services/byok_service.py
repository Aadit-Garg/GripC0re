"""
Provider-independent BYOK (Bring Your Own Key) AI integration layer.

Official REST endpoints verified during implementation:
- Google Gemini : POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent (header: x-goog-api-key)
- OpenAI        : POST https://api.openai.com/v1/chat/completions (header: Authorization: Bearer ...)
- Anthropic     : POST https://api.anthropic.com/v1/messages (headers: x-api-key, anthropic-version)
- OpenRouter    : POST https://openrouter.ai/api/v1/chat/completions (header: Authorization: Bearer ...)

SECURITY RULES:
- User API keys are encrypted at rest via Fernet (master key outside database).
- Plaintext keys are NEVER returned to the browser, stored in localStorage, or logged.
- Requests NEVER silently fall back to GripC0re's own API credentials on failure.
"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

import httpx
from fastapi import HTTPException
from sqlmodel import Session, select

from models import AIUsageRecord, ProviderCredential, utcnow
from security import decrypt_api_key, encrypt_api_key, mask_api_key, sanitize_error_message

# Reference pricing (USD per 1M tokens) — labeled clearly as approximate estimates.
PROVIDER_CATALOG = {
    "gemini": {
        "label": "Google Gemini",
        "default_model": "gemini-2.0-flash",
        "models": ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        "key_prefix_hint": "AIza…",
        "docs_url": "https://ai.google.dev/gemini-api/docs",
    },
    "openai": {
        "label": "OpenAI",
        "default_model": "gpt-4o-mini",
        "models": ["gpt-4o-mini", "gpt-4o", "o3-mini"],
        "key_prefix_hint": "sk-…",
        "docs_url": "https://platform.openai.com/docs/api-reference",
    },
    "anthropic": {
        "label": "Anthropic",
        "default_model": "claude-3-5-haiku-latest",
        "models": ["claude-3-5-haiku-latest", "claude-3-7-sonnet-20250219"],
        "key_prefix_hint": "sk-ant-…",
        "docs_url": "https://docs.anthropic.com/en/api/messages",
    },
    "openrouter": {
        "label": "OpenRouter",
        "default_model": "openai/gpt-4o-mini",
        "models": ["openai/gpt-4o-mini", "anthropic/claude-3.5-sonnet", "google/gemini-2.0-flash-001"],
        "key_prefix_hint": "sk-or-…",
        "docs_url": "https://openrouter.ai/docs",
    },
}

APPROX_PRICING_PER_1M = {
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "gemini-1.5-pro": (1.25, 5.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "claude-3-5-haiku-latest": (0.80, 4.00),
    "claude-3-7-sonnet-20250219": (3.00, 15.00),
}


def estimate_cost(model: str, in_tok: Optional[int], out_tok: Optional[int]) -> Optional[float]:
    if in_tok is None or out_tok is None:
        return None
    clean = model.split("/")[-1]
    rates = APPROX_PRICING_PER_1M.get(model) or APPROX_PRICING_PER_1M.get(clean)
    if not rates:
        return None
    return round((in_tok / 1_000_000) * rates[0] + (out_tok / 1_000_000) * rates[1], 6)


@dataclass
class AIResult:
    text: str
    model: str
    provider: str
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: int = 0


SYSTEM_GUARDRAIL = (
    "You are GripC0re's engineering research assistant. "
    "Be precise, concise, and technically rigorous. "
    "NEVER fabricate paper titles, authors, arXiv IDs, benchmark numbers, or citations. "
    "Clearly label what is established engineering knowledge versus hypothesis or suggested experiment."
)


class AIProviderAdapter(ABC):
    provider_id: str

    @abstractmethod
    def generate(self, api_key: str, model: str, prompt: str, system: str = SYSTEM_GUARDRAIL) -> AIResult:
        raise NotImplementedError

    def validate_key(self, api_key: str, model: str) -> AIResult:
        return self.generate(api_key=api_key, model=model, prompt="Reply with the single word: OK", system="Respond tersely.")


class GeminiAdapter(AIProviderAdapter):
    provider_id = "gemini"

    def generate(self, api_key: str, model: str, prompt: str, system: str = SYSTEM_GUARDRAIL) -> AIResult:
        t0 = time.perf_counter()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 900, "temperature": 0.3},
        }
        with httpx.Client(timeout=25.0) as client:
            res = client.post(url, headers=headers, json=payload)
        if res.status_code >= 400:
            raise RuntimeError(f"Gemini API error ({res.status_code}): {sanitize_error_message(res.text, api_key)}")
        data = res.json()
        candidates = data.get("candidates") or []
        text = ""
        if candidates:
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "\n".join(p.get("text", "") for p in parts if p.get("text"))
        usage = data.get("usageMetadata") or {}
        return AIResult(
            text=text.strip(),
            model=model,
            provider=self.provider_id,
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )


class OpenAIAdapter(AIProviderAdapter):
    provider_id = "openai"
    base_url = "https://api.openai.com/v1/chat/completions"

    def _extra_headers(self) -> dict[str, str]:
        return {}

    def generate(self, api_key: str, model: str, prompt: str, system: str = SYSTEM_GUARDRAIL) -> AIResult:
        t0 = time.perf_counter()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            **self._extra_headers(),
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 900,
            "temperature": 0.3,
        }
        with httpx.Client(timeout=25.0) as client:
            res = client.post(self.base_url, headers=headers, json=payload)
        if res.status_code >= 400:
            raise RuntimeError(f"{self.provider_id} API error ({res.status_code}): {sanitize_error_message(res.text, api_key)}")
        data = res.json()
        choices = data.get("choices") or []
        text = ((choices[0].get("message") or {}).get("content") or "") if choices else ""
        usage = data.get("usage") or {}
        return AIResult(
            text=text.strip(),
            model=model,
            provider=self.provider_id,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )


class OpenRouterAdapter(OpenAIAdapter):
    provider_id = "openrouter"
    base_url = "https://openrouter.ai/api/v1/chat/completions"

    def _extra_headers(self) -> dict[str, str]:
        return {"X-Title": "GripC0re Research Atlas"}


class AnthropicAdapter(AIProviderAdapter):
    provider_id = "anthropic"

    def generate(self, api_key: str, model: str, prompt: str, system: str = SYSTEM_GUARDRAIL) -> AIResult:
        t0 = time.perf_counter()
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": model,
            "max_tokens": 900,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        with httpx.Client(timeout=25.0) as client:
            res = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
        if res.status_code >= 400:
            raise RuntimeError(f"Anthropic API error ({res.status_code}): {sanitize_error_message(res.text, api_key)}")
        data = res.json()
        blocks = data.get("content") or []
        text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        usage = data.get("usage") or {}
        return AIResult(
            text=text.strip(),
            model=model,
            provider=self.provider_id,
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )


ADAPTERS: dict[str, AIProviderAdapter] = {
    "gemini": GeminiAdapter(),
    "openai": OpenAIAdapter(),
    "anthropic": AnthropicAdapter(),
    "openrouter": OpenRouterAdapter(),
}


def get_adapter(provider: str) -> AIProviderAdapter:
    adapter = ADAPTERS.get(provider)
    if not adapter:
        raise HTTPException(status_code=400, detail=f"Unsupported AI provider: {provider}")
    return adapter


def save_credential(
    session: Session,
    user_id: int,
    provider: str,
    plaintext_key: str,
    preferred_model: Optional[str] = None,
) -> ProviderCredential:
    if provider not in PROVIDER_CATALOG:
        raise HTTPException(status_code=400, detail="Unsupported provider.")
    model = (preferred_model or PROVIDER_CATALOG[provider]["default_model"]).strip()
    encrypted = encrypt_api_key(plaintext_key)
    mask = mask_api_key(plaintext_key)

    cred = session.exec(
        select(ProviderCredential).where(
            ProviderCredential.user_id == user_id,
            ProviderCredential.provider == provider,
        )
    ).first()
    if cred:
        cred.encrypted_api_key = encrypted
        cred.key_mask = mask
        cred.preferred_model = model
        cred.status = "saved"
        cred.last_error = ""
        cred.updated_at = utcnow()
    else:
        cred = ProviderCredential(
            user_id=user_id,
            provider=provider,
            encrypted_api_key=encrypted,
            key_mask=mask,
            preferred_model=model,
            status="saved",
        )
    session.add(cred)
    session.commit()
    session.refresh(cred)
    return cred


def validate_saved_credential(session: Session, user_id: int, provider: str) -> ProviderCredential:
    cred = session.exec(
        select(ProviderCredential).where(
            ProviderCredential.user_id == user_id,
            ProviderCredential.provider == provider,
        )
    ).first()
    if not cred:
        raise HTTPException(status_code=404, detail=f"No {provider} key saved for this account.")

    adapter = get_adapter(provider)
    plaintext = decrypt_api_key(cred.encrypted_api_key)
    try:
        adapter.validate_key(plaintext, cred.preferred_model)
        cred.status = "verified"
        cred.last_error = ""
        cred.last_validated_at = utcnow()
    except Exception as exc:
        cred.status = "invalid"
        cred.last_error = sanitize_error_message(str(exc), plaintext)
    cred.updated_at = utcnow()
    session.add(cred)
    session.commit()
    session.refresh(cred)
    return cred


def run_byok_assist(
    session: Session,
    user_id: int,
    provider: str,
    task_type: str,
    prompt: str,
    model_override: Optional[str] = None,
) -> tuple[AIResult, AIUsageRecord]:
    """Execute an AI request strictly with the authenticated user's own encrypted key."""
    cred = session.exec(
        select(ProviderCredential).where(
            ProviderCredential.user_id == user_id,
            ProviderCredential.provider == provider,
        )
    ).first()
    if not cred:
        raise HTTPException(
            status_code=400,
            detail=f"No {provider} API key connected. Add your own key in Settings → AI Integrations. GripC0re never silently falls back to platform keys.",
        )

    model = (model_override or cred.preferred_model).strip()
    adapter = get_adapter(provider)
    plaintext = decrypt_api_key(cred.encrypted_api_key)
    t0 = time.perf_counter()

    try:
        result = adapter.generate(api_key=plaintext, model=model, prompt=prompt)
        usage = AIUsageRecord(
            user_id=user_id,
            provider=provider,
            model=model,
            task_type=task_type,
            prompt_chars=len(prompt),
            response_chars=len(result.text),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            estimated_cost_usd=estimate_cost(model, result.input_tokens, result.output_tokens),
            latency_ms=result.latency_ms,
            status="ok",
        )
        session.add(usage)
        session.commit()
        session.refresh(usage)
        return result, usage
    except Exception as exc:
        safe_err = sanitize_error_message(str(exc), plaintext)
        usage = AIUsageRecord(
            user_id=user_id,
            provider=provider,
            model=model,
            task_type=task_type,
            prompt_chars=len(prompt),
            latency_ms=int((time.perf_counter() - t0) * 1000),
            status="error",
            error_message=safe_err,
        )
        session.add(usage)
        session.commit()
        raise HTTPException(status_code=502, detail=safe_err) from exc
