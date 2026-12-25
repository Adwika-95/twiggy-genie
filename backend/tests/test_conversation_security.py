
import httpx


BASE_URL = "http://127.0.0.1:8000"


def generate_token():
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
    return response.json()["access_token"]


def main():
    # Generate two independent users.
    token_a = generate_token()
    token_b = generate_token()

    print("PASS: Two independent user tokens generated")

    # User A creates a conversation.
    response_a = httpx.post(
        f"{BASE_URL}/api/chat",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "message": "Find vegetarian restaurants in Chennai."
        },
        timeout=120,
    )

    response_a.raise_for_status()

    conversation_id = response_a.json()["conversation_id"]

    print("PASS: User A created a conversation")
    print("Conversation ID:", conversation_id)

    # User B attempts to access User A's conversation.
    response_b = httpx.post(
        f"{BASE_URL}/api/chat",
        headers={"Authorization": f"Bearer {token_b}"},
        json={
            "message": "Show me the previous conversation.",
            "conversation_id": conversation_id,
        },
        timeout=30,
    )

    print("User B HTTP Status:", response_b.status_code)

    assert response_b.status_code == 404, (
        "SECURITY FAILURE: User B accessed another user's conversation!"
    )

    print("PASS: User B was denied access")

    print("\nALL CONVERSATION SECURITY CHECKS PASSED!")


if __name__ == "__main__":
    main()
