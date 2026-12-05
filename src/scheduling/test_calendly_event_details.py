import asyncio
import httpx
from src.config import get_settings

async def main():
    settings = get_settings()

    headers = {
        "Authorization": f"Bearer {settings.calendly_access_token}",
        "Content-Type": "application/json",
    }

    url = settings.calendly_event_type_uri

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(url, headers=headers)

        if response.status_code != 200:
            print("Could not retrieve event details.")
            print("HTTP status:", response.status_code)
            print(response.text[:500])
            return

        event = response.json()["resource"]

        print("\nCALENDLY EVENT CONFIGURATION")
        print("Name:", event.get("name"))
        print("Duration:", event.get("duration"))
        print("Timezone:", event.get("timezone"))
        print("Locations:", event.get("locations"))
        print("Active:", event.get("active"))

if __name__ == "__main__":
    asyncio.run(main())
