import pytest

from src.agent.booking_slot_selector import BookingSlotSelector

@pytest.fixture
def selector():
    return BookingSlotSelector()

@pytest.fixture
def available_slots():
    return [
        {
            "start_time": "2026-11-23T10:00:00+01:00",
            "end_time": "2026-11-23T11:00:00+01:00",
        },
        {
            "start_time": "2026-11-23T14:00:00+01:00",
            "end_time": "2026-11-23T15:00:00+01:00",
        },
        {
            "start_time": "2026-11-24T10:00:00+01:00",
            "end_time": "2026-11-24T11:00:00+01:00",
        },
    ]


def test_selects_first_slot(
    selector,
    available_slots,
):
    result = selector.select_slot(
        "I'll take the first one",
        available_slots,
    )

    assert result == available_slots[0]


def test_selects_second_slot(
    selector,
    available_slots,
):
    result = selector.select_slot(
        "The second appointment works",
        available_slots,
    )

    assert result == available_slots[1]


def test_selects_numbered_slot(
    selector,
    available_slots,
):
    result = selector.select_slot(
        "Number 3",
        available_slots,
    )

    assert result == available_slots[2]


def test_selects_option_number(
    selector,
    available_slots,
):
    result = selector.select_slot(
        "Option 2 please",
        available_slots,
    )

    assert result == available_slots[1]


def test_rejects_invalid_slot_number(
    selector,
    available_slots,
):
    result = selector.select_slot(
        "Number 10",
        available_slots,
    )

    assert result is None


def test_rejects_ambiguous_selection(
    selector,
    available_slots,
):
    result = selector.select_slot(
        "Maybe sometime next week",
        available_slots,
    )

    assert result is None

def test_handles_empty_slots(
    selector,
):
    result = selector.select_slot(
        "The first one",
        [],
    )

    assert result is None