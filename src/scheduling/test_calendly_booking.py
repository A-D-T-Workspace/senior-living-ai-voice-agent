import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import ValidationError

from src.scheduling.calendly_provider import CalendlyProvider
from src.scheduling.models import BookingRequest

LOCAL_TIMEZONE = ZoneInfo("Africa/Lagos")

async def main():
    print("\n=== SENIORLIVING AI: LIVE CALENDLY BOOKING TEST ===\n")

    provider = CalendlyProvider()

    today = datetime.now(LOCAL_TIMEZONE).date()

    print("Checking Calendly availability...")

    slots = await provider.get_availability(
        start_date=today,
        days=7,
        timezone_name="Africa/Lagos",
    )

    if not slots:
        print("No available appointments were returned.")
        return

    print(f"\nAvailable appointments: {len(slots)}\n")

    for index, slot in enumerate(slots, start=1):
        local_start = slot.start_time.astimezone(LOCAL_TIMEZONE)
        local_end = slot.end_time.astimezone(LOCAL_TIMEZONE)

        print(
            f"{index}. "
            f"{local_start.strftime('%A, %d %B %Y - %I:%M %p')} "
            f"to {local_end.strftime('%I:%M %p')} "
            f"(Nigeria time)"
        )

    try:
        selection = int(input("\nChoose an appointment number: "))

        if selection < 1 or selection > len(slots):
            print("Invalid appointment selection.")
            return

        selected_slot = slots[selection - 1]

    except ValueError:
        print("Please enter a valid number.")
        return

    print("\nEnter the test invitee details.")

    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    email = input("Email address: ").strip()

    try:
        booking_request = BookingRequest(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=None,
            appointment_type="introductory_consultation",
            preferred_start=selected_slot.start_time,
            timezone="Africa/Lagos",
        )

    except ValidationError as exc:
        print("\nInvalid booking details:")
        print(exc)
        return

    local_start = selected_slot.start_time.astimezone(LOCAL_TIMEZONE)

    print("\n=== BOOKING REVIEW ===")
    print(f"Name: {first_name} {last_name}")
    print(f"Email: {email}")
    print(f"Appointment: WillowBrook Senior-Living Consultation")
    print(f"Date and time: {local_start.strftime('%A, %d %B %Y - %I:%M %p')}")
    print("Timezone: Africa/Lagos")
    print("\nThis action will create a REAL Calendly appointment.")

    confirmation = input("\nType BOOK to confirm: ").strip()

    if confirmation != "BOOK":
        print("\nBooking cancelled. No appointment was created.")
        return

    print("\nSubmitting booking to Calendly...")

    try:
        result = await provider.create_booking(booking_request)

    except Exception:
        print(
            "\nBooking request failed or its result could not be verified."
        )
        print(
            "Check Calendly's scheduled events before attempting another "
            "booking. Do not retry blindly."
        )
        raise

    print("\n=== BOOKING RESULT ===")
    print(f"Status: {result.status}")
    print(f"Booking ID: {result.booking_id}")
    print(f"Invitee email: {result.invitee_email}")
    print(f"Start: {result.start_time}")
    print(f"End: {result.end_time}")
    print(f"Google Meet URL: {result.meeting_url or 'Not returned'}")
    print(f"Cancellation URL: {result.cancel_url or 'Not returned'}")
    print(f"Rescheduling URL: {result.reschedule_url or 'Not returned'}")

    if not result.meeting_url:
        print(
            "\nWARNING: Calendly did not return a Google Meet join URL. "
            "Check the scheduled event and its location details."
        )

if __name__ == "__main__":
    asyncio.run(main())
