
import asyncio
import httpx

from app.agent.genie import run_genie


BASE_URL = "http://127.0.0.1:8000"


async def main():
    # Create a temporary vegetarian evaluation account.
    response = httpx.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
        timeout=30,
    )

    response.raise_for_status()

    token = response.json()["access_token"]

    print("PASS: Evaluation JWT generated")
    print("\nUser request:")
    print("Find vegetarian restaurants in Chennai.")

    # Send the request to Genie.
    answer = await run_genie(
        message="Find vegetarian restaurants in Chennai.",
        access_token=token,
    )

    print("\nGenie's response:")
    print("-" * 50)
    print(answer)
    print("-" * 50)

    assert isinstance(answer, str)
    assert len(answer.strip()) > 0

    print("\nPASS: Gemini agent returned a response!")


if __name__ == "__main__":
    asyncio.run(main())
