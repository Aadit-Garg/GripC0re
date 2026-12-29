# GripC0re — BYOK (Bring Your Own Key) Integration

## Supported Providers & Verified Official REST Endpoints

| Provider | Endpoint | Auth Header | Default Model |
|---|---|---|---|
| **Google Gemini** | `POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` | `x-goog-api-key` | `gemini-2.0-flash` |
| **OpenAI** | `POST https://api.openai.com/v1/chat/completions` | `Authorization: Bearer ...` | `gpt-4o-mini` |
| **Anthropic** | `POST https://api.anthropic.com/v1/messages` | `x-api-key` + `anthropic-version: 2023-06-01` | `claude-3-5-haiku-latest` |
| **OpenRouter** | `POST https://openrouter.ai/api/v1/chat/completions` | `Authorization: Bearer ...` | `openai/gpt-4o-mini` |

## Architecture
All providers implement `AIProviderAdapter` in [`services/byok_service.py`](services/byok_service.py).

## Security Guarantees
- Keys are encrypted immediately on save using **Fernet** (`cryptography`), with `BYOK_ENCRYPTION_KEY` stored outside the database.
- Keys are **never** stored in `localStorage`, **never** returned in plaintext to the browser (masked as `AIza••••1234`), and **never** written to logs or error messages (`sanitize_error_message`).
- Isolated per `(user_id, provider)`.
- **Zero silent fallback:** If a user's key is missing, invalid, or rate-limited, GripC0re returns the provider error cleanly and **never** substitutes a GripC0re-funded API key.
- Every call records provider, model, task type, token counts (when returned by the provider), latency, status, and approximate estimated cost in `aiusagerecord`.

## AI Integrity Notice
The system prompt explicitly forbids fabricating citations, arXiv IDs, authors, or benchmark numbers, and the UI displays an attribution disclaimer alongside provider/model metadata on every response.
