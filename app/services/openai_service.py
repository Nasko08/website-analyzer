import asyncio

from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _get_client() -> AsyncOpenAI:
    """Construct an AsyncOpenAI client using the configured API key."""
    return AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY,
        max_retries=settings.OPENAI_MAX_RETRIES,
        timeout=30.0,
    )


async def chat_completion(
    system_prompt: str,
    user_message: str,
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> str:
    """Send a chat completion request to OpenAI and return the response text.

    Handles retries, rate limits, and timeouts. Logs token usage on every call.

    Args:
        system_prompt: The system-level instruction for the model.
        user_message: The user-turn content to complete.
        model: Override the default model from settings.
        max_tokens: Override the default max_tokens from settings.
        temperature: Override the default temperature from settings.

    Returns:
        The assistant's response text.

    Raises:
        RuntimeError: If the API call fails after all retries.
    """
    used_model = model or settings.OPENAI_MODEL
    used_max_tokens = max_tokens or settings.OPENAI_MAX_TOKENS
    used_temperature = temperature if temperature is not None else settings.OPENAI_TEMPERATURE

    client = _get_client()

    try:
        response = await client.chat.completions.create(
            model=used_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            max_tokens=used_max_tokens,
            temperature=used_temperature,
        )
    except APITimeoutError as exc:
        logger.error("openai_timeout", model=used_model, error=str(exc))
        raise RuntimeError("OpenAI request timed out. Please try again.") from exc
    except RateLimitError as exc:
        logger.error("openai_rate_limit", model=used_model, error=str(exc))
        raise RuntimeError("OpenAI rate limit reached. Please try again shortly.") from exc
    except APIError as exc:
        logger.error("openai_api_error", model=used_model, error=str(exc))
        raise RuntimeError(f"OpenAI API error: {exc.message}") from exc

    usage = response.usage
    logger.info(
        "openai_request_complete",
        model=used_model,
        prompt_tokens=usage.prompt_tokens if usage else 0,
        completion_tokens=usage.completion_tokens if usage else 0,
        total_tokens=usage.total_tokens if usage else 0,
    )

    content = response.choices[0].message.content
    return content or ""
