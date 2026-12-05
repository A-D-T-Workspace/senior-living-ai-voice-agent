import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from src.config import get_settings

async def main():
    settings = get_settings()

    headers = {
        "Authorization": f"Bearer {settings.calendly_access_token}",
        "Content-Type": "application/json",
    }

    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    end_time = start_time + timedelta(days=7)

    params = {
        "event_type": settings.calendly_event_type_uri,
        "start_time": start_time.isoformat().replace("+00:00", "Z"),
        "end_time": end_time.isoformat().replace("+00:00", "Z"),
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            "https://api.calendly.com/event_type_available_times",
            headers=headers,
            params=params,
        )

        if response.status_code != 200:
            print("Availability request failed.")
            print("HTTP status:", response.status_code)
            print("Response:", response.text[:500])
            return

        slots = response.json().get("collection", [])

        print(f"\nAVAILABLE APPOINTMENTS: {len(slots)}\n")

        for slot in slots:
            print("Start:", slot.get("start_time"))
            print("Status:", slot.get("status"))
            print("-" * 40)

if __name__ == "__main__":
    asyncio.run(main())
