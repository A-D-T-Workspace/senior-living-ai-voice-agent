import re
from enum import Enum

class ConfirmationIntent(str, Enum):
    CONFIRM = "confirm"
    DECLINE = "decline"
    UNCERTAIN = "uncertain"

class BookingConfirmationDetector:
    """Detects whether a caller confirms or declines a booking."""

    CONFIRMATION_PATTERNS = [
        r"\byes\b",
        r"\byes please\b",
        r"\byes, please\b",
        r"\byes go ahead\b",
        r"\bconfirm\b",
        r"\bconfirmed\b",
        r"\bbook it\b",
        r"\bplease book\b",
        r"\bgo ahead\b",
        r"\bthat works\b",
        r"\bthat sounds good\b",
        r"\bthat's fine\b",
        r"\bi agree\b",
        r"\bi'll take it\b",
        r"\bi would like that\b",
        r"\bproceed\b",
    ]

    DECLINE_PATTERNS = [
        r"\bno\b",
        r"\bno thanks\b",
        r"\bno thank you\b",
        r"\bdon't book\b",
        r"\bdo not book\b",
        r"\bcancel\b",
        r"\bnot now\b",
        r"\bi changed my mind\b",
        r"\bnever mind\b",
        r"\bnevermind\b",
        r"\bnot that one\b",
    ]

    def detect(self, message: str) -> ConfirmationIntent:
        if not message or not message.strip():
            return ConfirmationIntent.UNCERTAIN

        normalized = message.lower().strip()

        for pattern in self.DECLINE_PATTERNS:
            if re.search(pattern, normalized):
                return ConfirmationIntent.DECLINE

        for pattern in self.CONFIRMATION_PATTERNS:
            if re.search(pattern, normalized):
                return ConfirmationIntent.CONFIRM

        return ConfirmationIntent.UNCERTAIN
