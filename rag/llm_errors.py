"""Turns errors from the LLM client into a short reason that is safe to show.

The provider's own message is never passed on: OpenAI's "Incorrect API key"
text, for example, contains part of the key.
"""

from __future__ import annotations

from typing import Optional


def _llm_error_types() -> tuple[type[BaseException], ...]:
    """Base error classes of the installed clients; only one of them may be present."""
    types: list[type[BaseException]] = []
    try:
        from openai import APIError

        types.append(APIError)
    except ImportError:
        pass
    try:
        from ollama import ResponseError

        types.append(ResponseError)
    except ImportError:
        pass
    return tuple(types)


LLM_ERRORS = _llm_error_types()


def llm_error_reason(exc: BaseException) -> Optional[str]:
    """Why the language model could not answer, or None when `exc` is not an LLM client error."""
    if not isinstance(exc, LLM_ERRORS):
        return None
    status = getattr(exc, "status_code", None)
    if getattr(exc, "code", None) == "insufficient_quota":
        return "The language model account has no credits left"
    if status == 429:
        return "The language model is rate limited, try again shortly"
    if status in (401, 403):
        return "The language model rejected the API key"
    if status == 404:
        return "The configured language model was not found"
    if isinstance(status, int) and 400 <= status < 500:
        return f"The language model refused the request (HTTP {status})"
    if isinstance(status, int) and status >= 500:
        return f"The language model service failed (HTTP {status})"
    return "The language model could not be reached"
