import pytest

from src.agent.booking_intent import BookingIntentDetector

@pytest.fixture
def detector():
    return BookingIntentDetector()

@pytest.mark.parametrize(
    "message",
    [
        "I'd like to book a community tour.",
        "Can I schedule a visit?",
        "I want to reserve an appointment.",
        "Please arrange an appointment for my mother.",
        "I'd like to come and see the community.",
        "Can we visit next Tuesday?",
    ],
)
def test_detects_booking_intent(detector, message):
    result = detector.detect(message)

    assert result.detected is True

@pytest.mark.parametrize(
    "message",
    [
        "Do you offer community tours?",
        "What happens during a tour?",
        "Tell me about your appointment process.",
        "What facilities do you have?",
        "I want to learn more about the community.",
        "How much does senior living cost?",
    ],
)
def test_does_not_detect_information_requests(detector, message):
    result = detector.detect(message)

    assert result.detected is False

@pytest.mark.parametrize(
    "message",
    [
        "I'd like to book a tour.",
        "Can I schedule a visit?",
        "I want to reserve a community tour.",
    ],
)
def test_detects_community_tour_type(detector, message):
    result = detector.detect(message)

    assert result.detected is True
    assert result.appointment_type == "community_tour"

@pytest.mark.parametrize(
    "message",
    [
        "I'd like to book a consultation.",
        "Can I schedule a meeting with someone?",
        "I want to arrange a consultation.",
    ],
)
def test_detects_consultation_type(detector, message):
    result = detector.detect(message)

    assert result.detected is True
    assert result.appointment_type == "introductory_consultation"

def test_general_appointment_defaults_to_consultation(detector):
    result = detector.detect("I'd like to book an appointment.")

    assert result.detected is True
    assert result.appointment_type == "introductory_consultation"

def test_detector_is_case_insensitive(detector):
    result = detector.detect("I WOULD LIKE TO BOOK A TOUR.")

    assert result.detected is True
    assert result.appointment_type == "community_tour"