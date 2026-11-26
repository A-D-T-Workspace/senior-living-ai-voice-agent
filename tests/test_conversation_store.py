import pytest

from src.conversation.models import ConversationState
from src.storage.conversation_store import ConversationStore

@pytest.mark.asyncio
async def test_conversation_can_be_saved_and_retrieved(tmp_path):
    store = ConversationStore(
        f"sqlite:///{tmp_path / 'test.db'}"
    )
    await store.initialize()

    state = ConversationState(session_id="session-001")
    state.caller.first_name = "Eric"

    await store.save(state)

    retrieved = await store.get("session-001")

    assert retrieved is not None
    assert retrieved.session_id == "session-001"
    assert retrieved.caller.first_name == "Eric"

@pytest.mark.asyncio
async def test_conversation_persists_across_store_instances(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'test.db'}"

    first_store = ConversationStore(database_url)
    await first_store.initialize()

    state = ConversationState(session_id="session-002")
    await first_store.save(state)

    second_store = ConversationStore(database_url)
    await second_store.initialize()

    retrieved = await second_store.get("session-002")

    assert retrieved is not None
    assert retrieved.session_id == "session-002"

@pytest.mark.asyncio
async def test_missing_conversation_returns_none(tmp_path):
    store = ConversationStore(
        f"sqlite:///{tmp_path / 'test.db'}"
    )
    await store.initialize()

    assert await store.get("nonexistent") is None

@pytest.mark.asyncio
async def test_conversation_can_be_deleted(tmp_path):
    store = ConversationStore(
        f"sqlite:///{tmp_path / 'test.db'}"
    )
    await store.initialize()

    state = ConversationState(session_id="session-003")
    await store.save(state)

    await store.delete("session-003")

    assert await store.get("session-003") is None

@pytest.mark.asyncio
async def test_booking_state_persists_across_store_instances(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'booking_test.db'}"

    first_store = ConversationStore(database_url)
    await first_store.initialize()

    state = ConversationState(session_id="booking-session-001")

    state.booking.status = "awaiting_selection"
    state.booking.appointment_type = "community_tour"

    state.booking.available_slots = [
        {
            "start_time": "2026-11-25T10:00:00",
            "end_time": "2026-11-25T11:00:00",
        },
        {
            "start_time": "2026-11-25T14:00:00",
            "end_time": "2026-11-25T15:00:00",
        },
    ]

    state.booking.selected_slot = {
        "start_time": "2026-11-25T10:00:00",
        "end_time": "2026-11-25T11:00:00",
    }

    state.booking.confirmation = {
        "booking_id": "booking-001",
        "status": "confirmed",
    }

    await first_store.save(state)

    second_store = ConversationStore(database_url)
    await second_store.initialize()

    retrieved = await second_store.get("booking-session-001")

    assert retrieved is not None
    assert retrieved.booking.status == "awaiting_selection"
    assert retrieved.booking.appointment_type == "community_tour"

    assert len(retrieved.booking.available_slots) == 2
    assert retrieved.booking.available_slots[0]["start_time"] == (
        "2026-11-25T10:00:00"
    )

    assert retrieved.booking.selected_slot is not None
    assert retrieved.booking.selected_slot["start_time"] == (
        "2026-11-25T10:00:00"
    )

    assert retrieved.booking.confirmation is not None
    assert retrieved.booking.confirmation["booking_id"] == "booking-001"
    assert retrieved.booking.confirmation["status"] == "confirmed"