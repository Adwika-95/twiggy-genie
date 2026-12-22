
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_test_user():
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"

    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "TestPassword123",
            "city": "Chennai",
            "diet": "veg",
            "allergens": ["peanut"],
            "budget": 500,
        },
    )

    assert response.status_code == 201
    return response.json()


def test_register_and_login():
    registered = create_test_user()

    response = client.post(
        "/api/auth/login",
        json={
            "email": registered["user"]["email"],
            "password": "TestPassword123",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password():
    registered = create_test_user()

    response = client.post(
        "/api/auth/login",
        json={
            "email": registered["user"]["email"],
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def test_get_current_user_profile():
    registered = create_test_user()
    token = registered["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["user"]["email"] == registered["user"]["email"]
    assert data["profile"]["city"] == "Chennai"
    assert data["profile"]["diet"] == "veg"


def test_update_user_profile():
    registered = create_test_user()
    token = registered["access_token"]

    response = client.patch(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "diet": "jain",
            "budget": 400,
            "allergens": ["peanut", "dairy"],
        },
    )

    assert response.status_code == 200

    profile = response.json()["profile"]
    assert profile["diet"] == "jain"
    assert float(profile["budget"]) == 400
    assert profile["allergens"] == ["peanut", "dairy"]


def test_profile_requires_authentication():
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_duplicate_registration():
    registered = create_test_user()

    response = client.post(
        "/api/auth/register",
        json={
            "name": "Another User",
            "email": registered["user"]["email"],
            "password": "TestPassword123",
            "city": "Chennai",
        },
    )

    assert response.status_code == 409
