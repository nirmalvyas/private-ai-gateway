"""Regex-based PII detection and redaction helpers."""

import re

PII_PATTERNS = [
    ("email", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)),
    ("aadhaar_like", re.compile(r"(?<!\d)(?:\d{4}[ -]?){2}\d{4}(?!\d)")),
    ("pan_like", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE)),
    ("indian_mobile", re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)")),
]


def redact_text(text: str, placeholder="[REDACTED_{category}]"):
    """Replace recognized patterns and return redacted text with category counts.

    ``placeholder`` may use ``{category}``, which is replaced with the uppercase
    category name. Keeping the placeholder configurable preserves both existing
    route response formats.
    """
    redacted = text
    counts = {category: 0 for category, _ in PII_PATTERNS}
    for category, pattern in PII_PATTERNS:
        redacted, counts[category] = pattern.subn(placeholder.format(category=category.upper()), redacted)
    return redacted, counts
