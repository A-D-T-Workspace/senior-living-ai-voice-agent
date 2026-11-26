import re
import unicodedata
from dataclasses import dataclass

@dataclass(frozen=True)
class ParsedAge:
    age: int
    evidence: str
    is_correction: bool = False

YORUBA_AGE_PATTERNS = {
    "ọdún méjìlélọ́gọ́rin": 82,
    "odun mejilelogorin": 82,
    "ọdún méjìlélógọ́rin": 82,
    "odun mejilelogorin": 82,
}

def _normalize_text(value: str) -> str:
    """Normalize Unicode and whitespace without altering the original evidence."""
    value = unicodedata.normalize("NFC", value)
    return re.sub(r"\s+", " ", value).strip().casefold()

def _remove_diacritics(value: str) -> str:
    """Create a comparison-only form; never use this as returned evidence."""
    decomposed = unicodedata.normalize("NFD", value)
    return "".join(
        char
        for char in decomposed
        if unicodedata.category(char) != "Mn"
    )

def parse_numeric_age(message: str) -> ParsedAge | None:
    """
    Extract numeric ages, including explicit English corrections.
    """

    correction_pattern = (
        r"\b(?:i\s+meant|i\s+mean)\s+"
        r"(?P<corrected>\d{1,3})\s*,?\s+"
        r"not\s+(?P<previous>\d{1,3})\b"
    )

    correction = re.search(
        correction_pattern,
        message,
        flags=re.IGNORECASE,
    )

    if correction:
        age = int(correction.group("corrected"))
        previous_age = int(correction.group("previous"))

        if 0 <= age <= 120 and 0 <= previous_age <= 120:
            return ParsedAge(
                age=age,
                evidence=correction.group(0),
                is_correction=True,
            )

    patterns = [
        # English
        r"\b(\d{1,3})\s*(?:years?\s*old|years?|yrs?\s*old)\b",
        r"\b(?:aged?|age is)\s*(\d{1,3})\b",
        r"\b(?:is|am|are)\s+(\d{1,3})\b",

        # Yoruba
        r"\b(?:ọdún|odun)\s*(\d{1,3})\b",

        # Igbo
        r"\b(?:afọ|afo)\s*(\d{1,3})\b",

        # Hausa
        r"\b(?:shekara|shekaru)\s*(\d{1,3})\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, message, flags=re.IGNORECASE)

        if not match:
            continue

        age = int(match.group(1))

        if not 0 <= age <= 120:
            continue

        return ParsedAge(
            age=age,
            evidence=match.group(0),
        )

    return None

def parse_yoruba_word_age(message: str) -> ParsedAge | None:
    """Extract supported Yoruba age expressions and preserve exact evidence."""
    normalized_message = unicodedata.normalize("NFC", message)

    for expression, age in YORUBA_AGE_PATTERNS.items():
        normalized_expression = unicodedata.normalize("NFC", expression)

        match = re.search(
            re.escape(normalized_expression),
            normalized_message,
            flags=re.IGNORECASE,
        )

        if match:
            return ParsedAge(
                age=age,
                evidence=match.group(0),
            )

    return None

def extract_age(message: str, language: str = "en") -> ParsedAge | None:
    """
    Extract an explicitly supported age.

    Numeric ages are supported across the three target languages.
    Yoruba word-based support is deliberately limited to verified mappings.
    """
    numeric_result = parse_numeric_age(message)
    if numeric_result is not None:
        return numeric_result

    language = language.casefold().strip()

    if language == "yo":
        return parse_yoruba_word_age(message)

    return None
