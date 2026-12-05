from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlparse

import httpx

from src.config import get_settings
from src.scheduling.models import (
    AvailabilitySlot,
    BookingConfirmation,
    BookingRequest,
)

class CalendlyProvider:
    """Real Calendly Scheduling API provider."""

    BASE_URL = "https://api.calendly.com"
    APPOINTMENT_DURATION_MINUTES = 30

    def __init__(self):
        settings = get_settings()

        self.token = settings.calendly_access_token
        self.event_type_uri = settings.calendly_event_type_uri

        if not self.token:
            raise ValueError("Calendly access token is missing.")

        if not self.event_type_uri:
            raise ValueError("Calendly event type URI is missing.")

        parsed_uri = urlparse(self.event_type_uri)

        if (
            parsed_uri.scheme != "https"
            or parsed_uri.netloc != "api.calendly.com"
            or not parsed_uri.path.startswith("/event_types/")
        ):
            raise ValueError("Invalid Calendly event type URI.")

        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _utc_string(value: datetime) -> str:
        if value.tzinfo is None:
            raise ValueError("Datetime must include a timezone.")

        return (
            value.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )

    async def get_availability(
        self,
        start_date: date,
        days: int = 7,
        timezone_name: str = "Africa/Lagos",
    ) -> list[AvailabilitySlot]:

        if days < 1 or days > 31:
            raise ValueError("Availability window must be 1–31 days.")

        tz = ZoneInfo(timezone_name)

        now = datetime.now(tz)

        if start_date < now.date():
            raise ValueError("Availability start date cannot be in the past.")

        local_start = datetime.combine(
            start_date,
            time.min,
            tzinfo=tz,
        )

        if local_start <= now:
            local_start = now.replace(
                second=0,
                microsecond=0,
            ) + timedelta(minutes=1)

        local_end = datetime.combine(
            start_date + timedelta(days=days),
            time.min,
            tzinfo=tz,
        )

        params = {
            "event_type": self.event_type_uri,
            "start_time": self._utc_string(local_start),
            "end_time": self._utc_string(local_end),
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.BASE_URL}/event_type_available_times",
                headers=self.headers,
                params=params,
            )

            response.raise_for_status()

        collection = response.json().get("collection", [])

        slots = []

        for item in collection:
            if item.get("status") != "available":
                continue

            start = datetime.fromisoformat(
                item["start_time"].replace("Z", "+00:00")
            )

            end = start + timedelta(
                minutes=self.APPOINTMENT_DURATION_MINUTES
            )

            slots.append(
                AvailabilitySlot(
                    start_time=start,
                    end_time=end,
                )
            )

        return slots

    async def create_booking(
        self,
        request: BookingRequest,
    ) -> BookingConfirmation:

        preferred_start = request.preferred_start

        if preferred_start.tzinfo is None:
            preferred_start = preferred_start.replace(
                tzinfo=ZoneInfo(request.timezone)
            )

        preferred_start = preferred_start.astimezone(timezone.utc)

        payload = {
            "event_type": self.event_type_uri,
            "start_time": self._utc_string(preferred_start),
            "invitee": {
                "first_name": request.first_name,
                "last_name": request.last_name,
                "name": f"{request.first_name} {request.last_name}",
                "email": str(request.email),
                "timezone": request.timezone,
            },
            "location": {
                "kind": "google_conference",
            },
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.BASE_URL}/invitees",
                headers=self.headers,
                json=payload,
            )

            response.raise_for_status()

            invitee = response.json()["resource"]

            event_uri = invitee.get("event")

            if not event_uri:
                raise RuntimeError(
                    "Calendly created an invitee but returned no event URI."
                )

            event_response = await client.get(
                event_uri,
                headers=self.headers,
            )

            event_response.raise_for_status()

            event = event_response.json()["resource"]

        location = event.get("location") or {}

        meeting_url = location.get("join_url")

        start_time = datetime.fromisoformat(
            event["start_time"].replace("Z", "+00:00")
        )

        end_time = datetime.fromisoformat(
            event["end_time"].replace("Z", "+00:00")
        )

        return BookingConfirmation(
            booking_id=invitee["uri"],
            status="confirmed",
            appointment_type=request.appointment_type,
            start_time=start_time,
            end_time=end_time,
            invitee_email=request.email,
            meeting_url=meeting_url,
            cancel_url=invitee.get("cancel_url"),
            reschedule_url=invitee.get("reschedule_url"),
        )
