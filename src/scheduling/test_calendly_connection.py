import asyncio
import httpx
from src.config import get_settings

async def main():
    settings = get_settings()

    headers = {
        "Authorization": f"Bearer {settings.calendly_access_token}",
        "Content-Type": "application/json",
    }

    user_uri = "https://api.calendly.com/users/ddc4b95e-c957-49b1-b042-6cbabf940a38"

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            "https://api.calendly.com/event_types",
            headers=headers,
            params={
                "user": user_uri,
                "active": "true",
                "count": 100,
            },
        )

        if response.status_code != 200:
            print("Could not retrieve event types.")
            print("HTTP status:", response.status_code)
            print(response.text[:500])
            return

        event_types = response.json().get("collection", [])

        print("\nACTIVE CALENDLY EVENT TYPES\n")

        for event in event_types:
            print("Name:", event.get("name"))
            print("Duration:", event.get("duration"), "minutes")
            print("Event URI:", event.get("uri"))
            print("Scheduling URL:", event.get("scheduling_url"))
            print("-" * 50)

if __name__ == "__main__":
    asyncio.run(main())
