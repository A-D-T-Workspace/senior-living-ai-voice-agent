import pytest

from src.agent.booking_confirmation_detector import (
    BookingConfirmationDetector,
    ConfirmationIntent,
)

@pytest.fixture
def detector():
    return BookingConfirmationDetector()

@pytest.mark.parametrize(
    "message",
    [
        "Yes",
        "Yes, please",
        "Yes please",
        "Confirm",
        "Confirmed",
        "Book it",
        "Please book it",
        "Go ahead",
        "That works",
        "That sounds good",
        "That's fine",
        "I agree",
        "I'll take it",
        "Proceed",
    ],
)
def test_detects_confirmation(detector, message):
    result = detector.detect(message)

    assert result == ConfirmationIntent.CONFIRM

@pytest.mark.parametrize(
    "message",
    [
        "No",
        "No thanks",
        "No thank you",
        "Don't book it",
        "Do not book it",
        "Cancel",
        "Not now",
        "I changed my mind",
        "Never mind",
        "Not that one",
    ],
)
def test_detects_decline(detector, message):
    result = detector.detect(message)

    assert result == ConfirmationIntent.DECLINE

@pytest.mark.parametrize(
    "message",
    [
        "Maybe",
        "I'm not sure",
        "Can I think about it?",
        "What happens next?",
        "Tell me more",
        "",
    ],
)
def test_detects_uncertain_response(detector, message):
    result = detector.detect(message)

    assert result == ConfirmationIntent.UNCERTAIN

def test_confirmation_detection_is_case_insensitive(detector):
    result = detector.detect("YES PLEASE")

    assert result == ConfirmationIntent.CONFIRM

def test_decline_takes_priority(detector):
    result = detector.detect("No, don't book it")

    assert result == ConfirmationIntent.DECLINE