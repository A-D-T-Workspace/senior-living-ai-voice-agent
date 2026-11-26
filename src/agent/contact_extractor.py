import re
from dataclasses import dataclass

@dataclass
class ContactDetails:
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None

    @property
    def is_complete(self) -> bool:
        return all(
            [
                self.first_name,
                self.last_name,
                self.email,
                self.phone,
            ]
        )

class ContactDetailsExtractor:
    """Extract and validate caller contact details."""

    EMAIL_PATTERN = re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    )

    PHONE_PATTERN = re.compile(
        r"(?:\+?\d[\d\s().-]{7,}\d)"
    )

    NAME_PATTERNS = [
        re.compile(
            r"\bmy name is\s+([A-Za-z][A-Za-z'-]+)"
            r"\s+([A-Za-z][A-Za-z'-]+)",
            re.IGNORECASE,
        ),
        re.compile(
            r"\bi am\s+([A-Za-z][A-Za-z'-]+)"
            r"\s+([A-Za-z][A-Za-z'-]+)",
            re.IGNORECASE,
        ),
        re.compile(
            r"\bi'm\s+([A-Za-z][A-Za-z'-]+)"
            r"\s+([A-Za-z][A-Za-z'-]+)",
            re.IGNORECASE,
        ),
    ]

    def extract(self, message: str) -> ContactDetails:
        """Extract contact details from a caller message."""

        details = ContactDetails()

        email_match = self.EMAIL_PATTERN.search(message)

        if email_match:
            details.email = email_match.group(0).lower()

        phone_match = self.PHONE_PATTERN.search(message)

        if phone_match:
            details.phone = self._normalize_phone(
                phone_match.group(0)
            )

        for pattern in self.NAME_PATTERNS:
            name_match = pattern.search(message)

            if name_match:
                details.first_name = name_match.group(1)
                details.last_name = name_match.group(2)
                break

        return details

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        """Normalize phone number while preserving international prefix."""

        phone = phone.strip()

        digits = re.sub(r"\D", "", phone)

        if phone.startswith("+"):
            return f"+{digits}"

        return digits