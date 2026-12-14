"""Keyword-based recurring theme detection."""
import re
from collections import Counter
from app.models import Message, THEME_KEYWORDS, THEME_LABELS
from app.config import get_settings


# Whole-word patterns, built once. Plain substring counting would match
# "work" inside "workshop", "homework" and "network". The trailing (?:es|s)?
# keeps plurals ("meetings", "deadlines") counting, which they did before.
_KEYWORD_PATTERNS = {
    theme: [re.compile(rf"\b{re.escape(kw)}(?:es|s)?\b") for kw in keywords]
    for theme, keywords in THEME_KEYWORDS.items()
}


def detect_themes(messages: list[Message], threshold: int | None = None) -> list[dict]:
    """
    Detect recurring themes from user messages.

    Args:
        messages: List of Message objects (user messages only)
        threshold: Minimum occurrences to count as recurring (default from settings)

    Returns:
        List of theme dicts with keyword, count, and label, sorted by count desc
    """
    if threshold is None:
        threshold = get_settings().theme_threshold

    # Only analyze user messages
    user_messages = [m for m in messages if m.role == "user"]
    if not user_messages:
        return []

    # Combine all user content
    all_text = " ".join(m.content.lower() for m in user_messages)

    # Count keyword matches per theme
    theme_counts = Counter()
    for theme, patterns in _KEYWORD_PATTERNS.items():
        count = sum(len(p.findall(all_text)) for p in patterns)
        if count >= threshold:
            theme_counts[theme] = count

    # Build result sorted by count descending
    themes = [
        {
            "keyword": theme,
            "count": count,
            "label": THEME_LABELS.get(theme, theme.capitalize()),
        }
        for theme, count in theme_counts.most_common()
    ]

    return themes


def get_theme_keywords_for_prompt(themes: list[dict]) -> list[str]:
    """Extract theme keywords for injection into system prompt."""
    return [t["keyword"] for t in themes]


def format_themes_for_display(themes: list[dict]) -> str:
    """Format themes for UI display."""
    if not themes:
        return "No recurring themes yet"
    return " • ".join(f"{t['label']} ({t['count']})" for t in themes)
