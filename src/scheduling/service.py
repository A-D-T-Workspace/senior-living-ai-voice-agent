from datetime import date

from src.scheduling.models import (
    BookingRequest,
    AvailabilitySlot,
    BookingConfirmation,
)

class SchedulingService:
    """Application service for appointment scheduling."""

    def __init__(self, provider):
        self.provider = provider

    async def get_availability(
        self,
        start_date: date,
        days: int = 7,
        timezone_name: str = "Africa/Lagos",
    ) -> list[AvailabilitySlot]:

        return await self.provider.get_availability(
            start_date=start_date,
            days=days,
            timezone_name=timezone_name,
        )

    async def create_booking(
        self,
        request: BookingRequest,
    ) -> BookingConfirmation:

        return await self.provider.create_booking(request)
