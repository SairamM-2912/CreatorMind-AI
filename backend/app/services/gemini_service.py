import json
import logging
import time
from typing import Any, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel
from sqlalchemy.orm import Session
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.models import AIUsageLog

logger = logging.getLogger(__name__)
settings = get_settings()

T = TypeVar("T", bound=BaseModel)


class GeminiNotConfiguredError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing."""


class GeminiGenerationError(RuntimeError):
    """Raised when Gemini generation fails after retries."""


def _get_client() -> genai.Client:
    if not settings.gemini_configured:
        raise GeminiNotConfiguredError(
            "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in your environment to enable AI generation."
        )
    return genai.Client(api_key=settings.GEMINI_API_KEY)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _call_gemini_generate(
    client: genai.Client,
    model: str,
    contents: str,
    system_instruction: Optional[str],
    response_schema: Optional[Type[BaseModel]],
    temperature: float,
):
    config_kwargs: dict[str, Any] = {
        "temperature": temperature,
        "response_mime_type": "application/json",
    }
    if system_instruction:
        config_kwargs["system_instruction"] = system_instruction
    if response_schema is not None:
        config_kwargs["response_schema"] = response_schema

    return client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(**config_kwargs),
    )


def generate_structured_json(
    db: Session,
    user_id: int,
    module_name: str,
    operation: str,
    prompt: str,
    system_instruction: Optional[str] = None,
    response_schema: Optional[Type[T]] = None,
    temperature: float = 0.5,
) -> dict[str, Any]:
    """
    Call Gemini with structured JSON output, retry/rate-limit handling, and AIUsageLog tracking.
    """
    client = _get_client()
    model_name = settings.GEMINI_MODEL
    start = time.perf_counter()
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0

    try:
        response = _call_gemini_generate(
            client=client,
            model=model_name,
            contents=prompt,
            system_instruction=system_instruction,
            response_schema=response_schema,
            temperature=temperature,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        usage = getattr(response, "usage_metadata", None)
        if usage is not None:
            prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
            completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
            total_tokens = int(getattr(usage, "total_token_count", 0) or (prompt_tokens + completion_tokens))

        raw_text = response.text or "{}"
        parsed = json.loads(raw_text)

        if response_schema is not None:
            validated = response_schema.model_validate(parsed)
            parsed = validated.model_dump()

        db.add(
            AIUsageLog(
                user_id=user_id,
                module_name=module_name,
                model_name=model_name,
                operation=operation,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                latency_ms=latency_ms,
                status="success",
            )
        )
        db.commit()
        return parsed
    except GeminiNotConfiguredError:
        raise
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        logger.error("Gemini error in %s/%s: %s", module_name, operation, exc)
        db.add(
            AIUsageLog(
                user_id=user_id,
                module_name=module_name,
                model_name=model_name,
                operation=operation,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                latency_ms=latency_ms,
                status="error",
                error_message=str(exc)[:1000],
            )
        )
        db.commit()
        raise GeminiGenerationError(f"AI generation failed: {exc}") from exc


def generate_embedding(text: str) -> Optional[list[float]]:
    """
    Generate a 768-d embedding vector using Gemini embedding model.
    Returns None if GEMINI_API_KEY is not configured or embedding fails.
    """
    if not settings.gemini_configured or not text.strip():
        return None
    try:
        client = _get_client()
        resp = client.models.embed_content(
            model=settings.GEMINI_EMBEDDING_MODEL,
            contents=text[:6000],
        )
        embeddings = getattr(resp, "embeddings", None)
        if embeddings and len(embeddings) > 0:
            values = getattr(embeddings[0], "values", None)
            if values:
                return list(values)
    except Exception as exc:
        logger.warning("Embedding generation skipped: %s", exc)
    return None
