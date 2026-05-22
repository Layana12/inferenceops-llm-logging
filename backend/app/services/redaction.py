import re


EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)")
SECRET_RE = re.compile(r"\b(?:sk|pk|key|token|secret)[-_]?[A-Za-z0-9]{16,}\b", re.IGNORECASE)
LONG_NUMBER_RE = re.compile(r"\b\d{12,19}\b")


def redact_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = SECRET_RE.sub("[REDACTED_SECRET]", text)
    text = LONG_NUMBER_RE.sub("[REDACTED_NUMBER]", text)
    return text


def preview(value: str, limit: int) -> str:
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return f"{compact[:limit - 3]}..."
