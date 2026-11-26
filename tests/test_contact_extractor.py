import pytest

from src.agent.contact_extractor import ContactDetailsExtractor

@pytest.fixture
def extractor():
    return ContactDetailsExtractor()

def test_extracts_complete_contact_details(extractor):
    message = (
        "My name is John Doe. "
        "My email is john.doe@example.com "
        "and my phone number is +234 801 234 5678."
    )

    result = extractor.extract(message)

    assert result.first_name == "John"
    assert result.last_name == "Doe"
    assert result.email == "john.doe@example.com"
    assert result.phone == "+2348012345678"
    assert result.is_complete is True

def test_extracts_name_using_im_construction(extractor):
    result = extractor.extract(
        "I am Jane Smith."
    )

    assert result.first_name == "Jane"
    assert result.last_name == "Smith"

def test_extracts_name_using_im_contraction(extractor):
    result = extractor.extract(
        "I'm Michael Johnson."
    )

    assert result.first_name == "Michael"
    assert result.last_name == "Johnson"

def test_extracts_email_case_insensitively(extractor):
    result = extractor.extract(
        "Please use JOHN.DOE@EXAMPLE.COM."
    )

    assert result.email == "john.doe@example.com"

def test_extracts_phone_number_with_spaces(extractor):
    result = extractor.extract(
        "My number is 0801 234 5678."
    )

    assert result.phone == "08012345678"

def test_extracts_phone_number_with_dashes(extractor):
    result = extractor.extract(
        "Call me on 0801-234-5678."
    )

    assert result.phone == "08012345678"

def test_extracts_international_phone_number(extractor):
    result = extractor.extract(
        "My number is +234 (801) 234-5678."
    )

    assert result.phone == "+2348012345678"

def test_missing_details_are_none(extractor):
    result = extractor.extract(
        "I would like to book a tour."
    )

    assert result.first_name is None
    assert result.last_name is None
    assert result.email is None
    assert result.phone is None
    assert result.is_complete is False

def test_partial_details_are_not_complete(extractor):
    result = extractor.extract(
        "My name is John Doe and my email is john@example.com."
    )

    assert result.first_name == "John"
    assert result.last_name == "Doe"
    assert result.email == "john@example.com"
    assert result.phone is None
    assert result.is_complete is False

def test_empty_message_returns_empty_details(extractor):
    result = extractor.extract("")

    assert result.is_complete is False