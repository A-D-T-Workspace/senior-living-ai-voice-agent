from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

class BookingStatus(str, Enum):
    IDLE = "idle"
    COLLECTING_DETAILS = "collecting_details"
    AWAITING_AVAILABILITY = "awaiting_availability"
    AWAITING_SELECTION = "awaiting_selection"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CONFIRMED = "confirmed"
    FAILED = "failed"

@dataclass
class BookingWorkflow:
    """
    Deterministic state container for appointment booking.

    The LLM may help interpret caller responses, but it must not
    independently control booking state or claim a booking exists.
    """

    status: BookingStatus = BookingStatus.IDLE

    appointment_type: str | None = None

    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None

    available_slots: list[Any] = field(default_factory=list)
    selected_slot: Any | None = None

    confirmation: Any | None = None

    error_message: str | None = None

    @property
    def is_active(self) -> bool:
        return self.status not in {
            BookingStatus.IDLE,
            BookingStatus.CONFIRMED,
            BookingStatus.FAILED,
        }

    @property
    def has_contact_details(self) -> bool:
        return all(
            [
                self.first_name,
                self.last_name,
                self.email,
                self.phone,
            ]
        )

    @property
    def has_available_slots(self) -> bool:
        return len(self.available_slots) > 0

    @property
    def has_selected_slot(self) -> bool:
        return self.selected_slot is not None

    @property
    def is_confirmed(self) -> bool:
        return (
            self.status == BookingStatus.CONFIRMED
            and self.confirmation is not None
        )

    def start(self, appointment_type: str) -> None:
        """Start a new booking workflow."""

        self.reset()

        self.appointment_type = appointment_type
        self.status = BookingStatus.COLLECTING_DETAILS

    def update_contact_details(
        self,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
    ) -> None:
        """Update caller contact information."""

        if first_name is not None:
            self.first_name = first_name.strip()

        if last_name is not None:
            self.last_name = last_name.strip()

        if email is not None:
            self.email = email.strip()

        if phone is not None:
            self.phone = phone.strip()

    def mark_awaiting_availability(self) -> None:
        """Move workflow to availability retrieval."""

        if not self.has_contact_details:
            raise ValueError(
                "Contact details must be collected before checking availability."
            )

        if not self.appointment_type:
            raise ValueError(
                "Appointment type must be selected before checking availability."
            )

        self.status = BookingStatus.AWAITING_AVAILABILITY

    def set_available_slots(self, slots: list[Any]) -> None:
        """Store availability returned by the scheduling provider."""

        if self.status != BookingStatus.AWAITING_AVAILABILITY:
            raise ValueError(
                "Availability cannot be set in the current workflow state."
            )

        self.available_slots = list(slots)

        if not self.available_slots:
            self.status = BookingStatus.FAILED
            self.error_message = "No availability was returned."

            return

        self.status = BookingStatus.AWAITING_SELECTION

    def select_slot(self, slot: Any) -> None:
        """Select a slot that exists in provider-returned availability."""

        if self.status != BookingStatus.AWAITING_SELECTION:
            raise ValueError(
                "A slot cannot be selected in the current workflow state."
            )

        if slot not in self.available_slots:
            raise ValueError(
                "The selected slot was not returned by the scheduling provider."
            )

        self.selected_slot = slot
        self.status = BookingStatus.AWAITING_CONFIRMATION

    def confirm_booking(self, confirmation: Any) -> None:
        """
        Mark the workflow confirmed only after the scheduling provider
        returns a booking confirmation.
        """

        if self.status != BookingStatus.AWAITING_CONFIRMATION:
            raise ValueError(
                "Booking cannot be confirmed in the current workflow state."
            )

        if confirmation is None:
            raise ValueError(
                "A valid provider confirmation is required."
            )

        self.confirmation = confirmation
        self.status = BookingStatus.CONFIRMED
        self.error_message = None

    def fail(self, error_message: str) -> None:
        """Mark the booking workflow as failed."""

        self.status = BookingStatus.FAILED
        self.error_message = error_message

    def reset(self) -> None:
        """Reset the workflow."""

        self.status = BookingStatus.IDLE

        self.appointment_type = None

        self.first_name = None
        self.last_name = None
        self.email = None
        self.phone = None

        self.available_slots = []
        self.selected_slot = None

        self.confirmation = None
        self.error_message = None