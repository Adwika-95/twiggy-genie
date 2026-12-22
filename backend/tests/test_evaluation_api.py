
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_evaluation_token():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Chennai",
            "budget": 500,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["user_id"] > 0
    assert data["profile"]["diet"] == "veg"


def test_evaluation_token_authenticates_user():
    token_response = client.post(
        "/api/eval/token",
        json={
            "diet": "jain",
            "allergens": ["dairy"],
            "city": "Mumbai",
            "budget": 700,
        },
    )

    assert token_response.status_code == 200

    token = token_response.json()["access_token"]

    profile_response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert profile_response.status_code == 200

    profile = profile_response.json()["profile"]

    assert profile["diet"] == "jain"
    assert profile["city"] == "Mumbai"
    assert profile["allergens"] == ["dairy"]
    assert float(profile["budget"]) == 700


def test_evaluation_token_rejects_invalid_diet():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "vegan",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
    )

    assert response.status_code == 422
