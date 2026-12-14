import logging
import os
from typing import Any, Sequence

from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_MODEL_FALLBACKS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
)


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    return genai.Client(api_key=api_key)


def generate_content_with_fallback(
    client: genai.Client,
    contents: Any,
    config: Any = None,
    models: Sequence[str] = DEFAULT_MODEL_FALLBACKS,
):
    """Call Gemini generate_content, rolling back to fallback models on 404/429/5xx."""
    last_error: Exception | None = None

    for model_name in models:
        try:
            kwargs: dict[str, Any] = {
                "model": model_name,
                "contents": contents,
            }
            if config is not None:
                kwargs["config"] = config
            return client.models.generate_content(**kwargs)
        except errors.ServerError as error:
            logger.warning(
                "Gemini model %s unavailable (%s); trying next fallback",
                model_name,
                error,
            )
            last_error = error
        except errors.ClientError as error:
            if error.code in (404, 429):
                logger.warning(
                    "Gemini model %s failed with %s; trying next fallback",
                    model_name,
                    error.code,
                )
                last_error = error
                continue
            raise

    if last_error is not None:
        raise last_error
    raise RuntimeError("No Gemini models configured for fallback")
