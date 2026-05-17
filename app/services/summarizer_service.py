from app.core.constants import SUMMARY_SYSTEM_PROMPT
from app.core.logging import get_logger
from app.services.openai_service import chat_completion

logger = get_logger(__name__)


async def generate_summary(visible_text: str, url: str) -> str:
    """Generate a 2-3 sentence company summary from scraped visible text.

    Sends the visible page text to GPT-4o and returns a concise, factual
    business description covering what the company does, who they serve,
    and their value proposition.

    Args:
        visible_text: Cleaned visible text extracted from the website.
        url: The source URL (used for logging context).

    Returns:
        A 2-3 sentence company summary string.

    Raises:
        RuntimeError: If the OpenAI call fails.
    """
    logger.info("generating_summary", url=url)

    user_message = (
        f"Website URL: {url}\n\n"
        f"Website content:\n{visible_text[:4000]}"
    )

    summary = await chat_completion(
        system_prompt=SUMMARY_SYSTEM_PROMPT,
        user_message=user_message,
        max_tokens=256,
        temperature=0.3,
    )

    logger.info("summary_generated", url=url, length=len(summary))
    return summary.strip()
