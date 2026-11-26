import pytest

from src.conversation.age_parser import extract_age

@pytest.mark.parametrize(
    ("message", "language", "expected_age"),
    [
        ("My mother is 82 years old.", "en", 82),
        ("Ó ti pé ọdún 82.", "yo", 82),
        ("Nne m dị afọ 75.", "ig", 75),
        ("Mahaifiyata tana da shekaru 80.", "ha", 80),
        ("She is 65.", "en", 65),
    ],
)
def test_extract_numeric_age(message, language, expected_age):
    result = extract_age(message, language)

    assert result is not None
    assert result.age == expected_age
    assert result.evidence in message

def test_extract_yoruba_age_in_words():
    message = "Ó ti pé ọdún méjìlélọ́gọ́rin."

    result = extract_age(message, "yo")

    assert result is not None
    assert result.age == 82
    assert result.evidence in message

def test_rejects_unknown_yoruba_age_expression():
    message = "Ó ti pé ọdún mélòó."

    result = extract_age(message, "yo")

    assert result is None

def test_rejects_age_outside_supported_range():
    result = extract_age("My mother is 150 years old.", "en")

    assert result is None

def test_rejects_message_without_age():
    result = extract_age(
        "I am looking for a place where my mother can live.",
        "en",
    )

    assert result is None

def test_yoruba_age_evidence_preserves_original_text():
    message = "Ó ti pé ọdún méjìlélọ́gọ́rin."

    result = extract_age(message, "yo")

    assert result is not None
    assert result.evidence == "ọdún méjìlélọ́gọ́rin"
    assert result.evidence in message

def test_extracts_corrected_age():
    message = "I meant 83, not 82."

    result = extract_age(message, "en")

    assert result is not None
    assert result.age == 83
    assert result.evidence == "I meant 83, not 82"
    assert result.is_correction is True