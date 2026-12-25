
import httpx

from app.database.session import SessionLocal
from app.models import ChatMessage, Conversation


BASE_URL = "http://127.0.0.1:8000"


def main():
    # Generate an evaluation JWT.
    token_response = httpx.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
        timeout=30,
    )

    token_response.raise_for_status()
    token = token_response.json()["access_token"]

    print("PASS: Evaluation JWT generated")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # First message: create a conversation.
    first_response = httpx.post(
        f"{BASE_URL}/api/chat",
        headers=headers,
        json={
            "message": "Find vegetarian restaurants in Chennai."
        },
        timeout=120,
    )

    print("First message HTTP Status:", first_response.status_code)
    first_response.raise_for_status()

    first_result = first_response.json()

    conversation_id = first_result["conversation_id"]

    assert isinstance(conversation_id, int)
    assert first_result["response"].strip()

    print("PASS: Conversation created")
    print("Conversation ID:", conversation_id)

    print("\nFirst response:")
    print("-" * 50)
    print(first_result["response"])
    print("-" * 50)

    # Second message: continue the same conversation.
    second_response = httpx.post(
        f"{BASE_URL}/api/chat",
        headers=headers,
        json={
            "message": "Show me the menu of the second restaurant you listed.",
            "conversation_id": conversation_id,
        },
        timeout=120,
    )

    print("\nSecond message HTTP Status:", second_response.status_code)
    second_response.raise_for_status()

    second_result = second_response.json()

    assert second_result["conversation_id"] == conversation_id
    assert second_result["response"].strip()

    print("PASS: Existing conversation continued")

    print("\nSecond response:")
    print("-" * 50)
    print(second_result["response"])
    print("-" * 50)

    # Verify conversation and messages in PostgreSQL.
    with SessionLocal() as db:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()

        assert conversation is not None

        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.id)
            .all()
        )

        assert len(messages) == 4

        assert messages[0].role == "user"
        assert messages[1].role == "assistant"
        assert messages[2].role == "user"
        assert messages[3].role == "assistant"

    print("\nPASS: Conversation exists in PostgreSQL")
    print("PASS: All four messages persisted")
    print("\nALL CONVERSATION MEMORY CHECKS PASSED!")


if __name__ == "__main__":
    main()
