import pytest

from src.scheduling.workflow import (
    BookingStatus,
    BookingWorkflow,
)

@pytest.fixture
def workflow():
    return BookingWorkflow()

def test_initial_workflow_state(workflow):
    assert workflow.status == BookingStatus.IDLE
    assert workflow.is_active is False
    assert workflow.is_confirmed is False

def test_start_booking_workflow(workflow):
    workflow.start("community_tour")

    assert workflow.status == BookingStatus.COLLECTING_DETAILS
    assert workflow.appointment_type == "community_tour"
    assert workflow.is_active is True

def test_update_contact_details(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    assert workflow.first_name == "John"
    assert workflow.last_name == "Doe"
    assert workflow.email == "john@example.com"
    assert workflow.phone == "+2348012345678"
    assert workflow.has_contact_details is True

def test_contact_details_are_trimmed(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name=" John ",
        last_name=" Doe ",
        email=" john@example.com ",
        phone=" +2348012345678 ",
    )

    assert workflow.first_name == "John"
    assert workflow.last_name == "Doe"
    assert workflow.email == "john@example.com"
    assert workflow.phone == "+2348012345678"

def test_cannot_check_availability_without_contact_details(workflow):
    workflow.start("community_tour")

    with pytest.raises(ValueError):
        workflow.mark_awaiting_availability()

def test_can_check_availability_after_collecting_details(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.mark_awaiting_availability()

    assert workflow.status == BookingStatus.AWAITING_AVAILABILITY

def test_available_slots_transition_to_selection(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.mark_awaiting_availability()

    slots = [
        "slot_1",
        "slot_2",
    ]

    workflow.set_available_slots(slots)

    assert workflow.status == BookingStatus.AWAITING_SELECTION
    assert workflow.available_slots == slots
    assert workflow.has_available_slots is True

def test_empty_availability_fails_workflow(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.mark_awaiting_availability()

    workflow.set_available_slots([])

    assert workflow.status == BookingStatus.FAILED
    assert workflow.error_message is not None

def test_cannot_select_unavailable_slot(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.mark_awaiting_availability()

    workflow.set_available_slots(["slot_1", "slot_2"])

    with pytest.raises(ValueError):
        workflow.select_slot("slot_3")

def test_select_available_slot(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.mark_awaiting_availability()

    workflow.set_available_slots(["slot_1", "slot_2"])

    workflow.select_slot("slot_1")

    assert workflow.selected_slot == "slot_1"
    assert workflow.status == BookingStatus.AWAITING_CONFIRMATION
    assert workflow.has_selected_slot is True

def test_booking_confirmation_requires_correct_state(workflow):
    with pytest.raises(ValueError):
        workflow.confirm_booking(
            {"booking_id": "BOOK-123"}
        )

def test_confirm_booking(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.mark_awaiting_availability()

    workflow.set_available_slots(["slot_1"])

    workflow.select_slot("slot_1")

    confirmation = {
        "booking_id": "BOOK-123",
        "status": "confirmed",
    }

    workflow.confirm_booking(confirmation)

    assert workflow.status == BookingStatus.CONFIRMED
    assert workflow.confirmation == confirmation
    assert workflow.is_confirmed is True
    assert workflow.is_active is False

def test_failed_workflow(workflow):
    workflow.start("community_tour")

    workflow.fail("Scheduling provider unavailable.")

    assert workflow.status == BookingStatus.FAILED
    assert workflow.error_message == "Scheduling provider unavailable."
    assert workflow.is_active is False

def test_reset_workflow(workflow):
    workflow.start("community_tour")

    workflow.update_contact_details(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+2348012345678",
    )

    workflow.reset()

    assert workflow.status == BookingStatus.IDLE
    assert workflow.appointment_type is None
    assert workflow.first_name is None
    assert workflow.last_name is None
    assert workflow.email is None
    assert workflow.phone is None
    assert workflow.available_slots == []
    assert workflow.selected_slot is None
    assert workflow.confirmation is None
    assert workflow.error_message is None