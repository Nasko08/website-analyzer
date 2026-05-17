from app.core.constants import OUTREACH_SYSTEM_PROMPT
from app.core.logging import get_logger
from app.services.openai_service import chat_completion

logger = get_logger(__name__)


async def generate_outreach_ideas(
    summary: str,
    technologies: list[str],
    seo_suggestions: list[str],
    url: str,
) -> list[str]:
    """Generate 3 personalized B2B outreach angles for a company.

    Combines the company summary, detected tech stack, and SEO issues into a
    prompt and asks GPT-4o to produce specific, actionable outreach hooks.

    Args:
        summary: Company summary from summarizer_service.
        technologies: Detected tech stack from techstack_service.
        seo_suggestions: SEO issues from seo_service.
        url: The source URL (used for logging context).

    Returns:
        List of 3 outreach idea strings.

    Raises:
        RuntimeError: If the OpenAI call fails.
    """
    logger.info("generating_outreach", url=url)

    tech_str = ", ".join(technologies) if technologies else "unknown"
    seo_str = "\n- ".join(seo_suggestions[:5]) if seo_suggestions else "none detected"

    user_message = (
        f"Company website: {url}\n\n"
        f"Company summary:\n{summary}\n\n"
        f"Tech stack: {tech_str}\n\n"
        f"SEO issues:\n- {seo_str}\n\n"
        "Generate exactly 3 personalized outreach angles as a numbered list (1. 2. 3.)."
    )

    raw = await chat_completion(
        system_prompt=OUTREACH_SYSTEM_PROMPT,
        user_message=user_message,
        max_tokens=512,
        temperature=0.7,
    )

    ideas = _parse_numbered_list(raw)
    logger.info("outreach_generated", url=url, count=len(ideas))
    return ideas


def _parse_numbered_list(text: str) -> list[str]:
    """Extract items from a numbered list response, falling back to line-split."""
    import re

    items = re.findall(r"^\d+[\.\)]\s*(.+)", text, re.MULTILINE)
    if items:
        return [item.strip() for item in items if item.strip()]

    # Fallback: split by newlines
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[:3]
