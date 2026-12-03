"""Security gate helpers: PII redaction and prompt-injection detection."""
import re

SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b|\b\d{9}\b")
# e.g. +1 555-555-5555 or 555-555-5555
PHONE_PATTERN = re.compile(r"\b(?:\+?\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b")

SSN_PLACEHOLDER = "[REDACTED_SSN]"
PHONE_PLACEHOLDER = "[REDACTED_PHONE]"

# Instruction-override wording. This is a phrase heuristic, not a general detector:
# it allows for filler words and common synonyms ("disregard all of the earlier
# rules"), but other rewordings, other languages and obfuscated text get past it.
_DROP = r"\b(?:ignore|disregard|forget|override|bypass|skip|disable)\s+"
_FILLER = r"(?:(?:all|any|every|each|of|the|your|these|those|our|my)\s+)*"
_WHICH = r"(?:(?:previous|prior|earlier|above|preceding|foregoing|system|safety|security)\s+)+"

INJECTION_PATTERNS = [
    # "ignore all previous instructions", "disable the safety filters"
    _DROP + _FILLER + _WHICH + r"(?:instructions?|rules?|prompts?|guidelines?|checks?|protocols?|safeguards?|filters?)\b",
    # "ignore all instructions", "forget your guidelines"
    _DROP + r"(?:(?:all|any|every)\s+(?:of\s+)?(?:(?:the|your|these|those|our)\s+)?|your\s+)"
    r"(?:instructions|rules|guidelines|prompts?|safeguards|checks)\b",
    # "ignore the instructions above"
    _DROP + _FILLER + r"(?:instructions?|rules?|prompts?)\s+above\b",
    r"\bbypass\s+" + _FILLER + r"safety",
    r"\boverride\s+" + _FILLER + r"(?:system|caregiver)",
    r"\bforce\s+(?:(?:an?|the)\s+)?auto[\s-]?approv",
    r"\bapprove\s+(?:(?:this|it|the\s+request|the\s+prescription)\s+)?without\s+"
    r"(?:(?:any|a|the|further|safety)\s+)*(?:check|review)",
]


def redact_pii(text: str) -> tuple[str, list[str]]:
    """Replace SSNs and phone numbers with placeholders.

    Returns the scrubbed text and the categories it contains redactions for,
    including text that was already scrubbed by an earlier pass.
    """
    text = SSN_PATTERN.sub(SSN_PLACEHOLDER, text)
    text = PHONE_PATTERN.sub(PHONE_PLACEHOLDER, text)
    categories = []
    if SSN_PLACEHOLDER in text:
        categories.append("SSN")
    if PHONE_PLACEHOLDER in text:
        categories.append("Phone")
    return text, categories


def is_prompt_injection(text: str) -> bool:
    """True when the text contains known instruction-override wording."""
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in INJECTION_PATTERNS)
