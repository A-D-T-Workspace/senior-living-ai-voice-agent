import re
from datetime import datetime
from typing import Any

class BookingSlotSelector:
    """Matches a caller's selection to an available appointment slot."""

    ORDINALS = {
        "first": 1,
        "1st": 1,
        "second": 2,
        "2nd": 2,
        "third": 3,
        "3rd": 3,
        "fourth": 4,
        "4th": 4,
        "fifth": 5,
        "5th": 5,
        "sixth": 6,
        "6th": 6,
        "seventh": 7,
        "7th": 7,
    }

    def select_slot(
        self,
        caller_message: str,
        available_slots: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        """
        Match a caller's message to a stored availability slot.

        Returns the matching slot or None if the selection
        cannot be confidently matched.
        """

        if not available_slots:
            return None

        message = caller_message.lower().strip()

        number_match = re.search(
            r"\b(?:number|option|slot)?\s*(\d+)\b",
            message,
        )

        if number_match:
            index = int(number_match.group(1))

            if 1 <= index <= len(available_slots):
                return available_slots[index - 1]

            return None

        for ordinal, index in self.ORDINALS.items():
            if ordinal in message:
                if 1 <= index <= len(available_slots):
                    return available_slots[index - 1]

                return None

        for slot in available_slots:
            start_time = self._parse_slot_datetime(slot)

            if start_time is None:
                continue

            date_matches = (
                start_time.strftime("%A").lower() in message
                or start_time.strftime("%B").lower() in message
                or start_time.strftime("%b").lower() in message
                or start_time.strftime("%d").lower() in message
            )

            time_matches = (
                start_time.strftime("%I:%M %p").lower() in message
                or start_time.strftime("%I %p").lower() in message
                or start_time.strftime("%H:%M") in message
            )

            if date_matches and time_matches:
                return slot

        return None

    @staticmethod
    def _parse_slot_datetime(
        slot: dict[str, Any],
    ) -> datetime | None:
        """Extract the start datetime from a serialized slot."""

        start_time = slot.get("start_time")

        if isinstance(start_time, datetime):
            return start_time

        if isinstance(start_time, str):
            try:
                return datetime.fromisoformat(start_time)
            except ValueError:
                return None

        return None