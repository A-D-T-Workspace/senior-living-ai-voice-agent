import re
from dataclasses import dataclass
from typing import Literal

AppointmentType = Literal[
    "community_tour",
    "introductory_consultation",
]

@dataclass(frozen=True)
class BookingIntent:
    detected: bool
    appointment_type: AppointmentType | None = None


class BookingIntentDetector:
    """Detect explicit appointment-booking intent."""

    BOOKING_PATTERNS = [
        r"\bbook\b",
        r"\bbooking\b",
        r"\bschedule\b",
        r"\bscheduling\b",
        r"\breserve\b",
        r"\breservation\b",
        r"\bmake an appointment\b",
        r"\bset up an appointment\b",
        r"\barrange an appointment\b",
        r"\bappointment for\b",
        r"\bappointment on\b",
        r"\bi would like to visit\b",
        r"\bi'd like to visit\b",
        r"\bi want to visit\b",
        r"\bi would like to come\b",
        r"\bi'd like to come\b",
        r"\bi want to come\b",
        r"\bcan i visit\b",
        r"\bcan we visit\b",
        r"\bcan i come\b",
        r"\bcan we come\b",
        r"\barrange\b",
        r"\borganize\b",
        r"\bset up\b",
    ]

    TOUR_PATTERNS = [
        r"\btour\b",
        r"\bvisit\b",
        r"\bshow(?:ing)? around\b",
        r"\bsee the community\b",
        r"\bsee the facility\b",
    ]

    CONSULTATION_PATTERNS = [
        r"\bconsultation\b",
        r"\bconsult\b",
        r"\bmeeting with\b",
        r"\bspeak with\b",
        r"\btalk with\b",
        r"\btalk to\b",
    ]

    def detect(self, message: str) -> BookingIntent:
        """Detect explicit booking intent and appointment type."""

        normalized = message.lower().strip()

        has_booking_intent = any(
            re.search(pattern, normalized)
            for pattern in self.BOOKING_PATTERNS
        )

        if not has_booking_intent:
            return BookingIntent(detected=False)

        appointment_type = self._detect_appointment_type(normalized)

        return BookingIntent(
            detected=True,
            appointment_type=appointment_type,
        )

    def _detect_appointment_type(
        self,
        message: str,
    ) -> AppointmentType:
        """Determine the requested appointment type."""

        is_consultation = any(
            re.search(pattern, message)
            for pattern in self.CONSULTATION_PATTERNS
        )

        if is_consultation:
            return "introductory_consultation"

        is_tour = any(
            re.search(pattern, message)
            for pattern in self.TOUR_PATTERNS
        )

        if is_tour:
            return "community_tour"

        return "introductory_consultation"