from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database.session import SessionLocal
from app.models import Dish, Restaurant, UserProfile

client = TestClient(app)


def create_test_user():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
    )
    assert response.status_code == 200, response.text

    data = response.json()
    token = data["access_token"]
    user_id = data["user_id"]

    with SessionLocal() as db:
        profile = db.get(UserProfile, user_id)
        profile.delivery_address = "Test Address, Chennai"
        db.commit()

        restaurant_query = (
            select(Restaurant)
            .where(
                Restaurant.city.ilike("Chennai"),
                Restaurant.is_open.is_(True),
            )
            .limit(1)
        )
        restaurant = db.scalar(restaurant_query)

        assert restaurant is not None, "No open restaurant found in Chennai."

        dish_query = (
            select(Dish)
            .where(
                Dish.restaurant_id == restaurant.id,
                Dish.veg_type == "veg",
                Dish.price <= 500,
            )
            .limit(1)
        )
        dish = db.scalar(dish_query)

        assert dish is not None, "No suitable vegetarian dish found."

        dish_id = dish.id

    headers = {"Authorization": f"Bearer {token}"}

    cart_response = client.post(
        "/api/cart/items",
        json={"dish_id": dish_id, "quantity": 1},
        headers=headers,
    )
    assert cart_response.status_code == 200, cart_response.text

    return headers


def test_order_preview_creates_confirmation():
    headers = create_test_user()

    response = client.post(
        "/api/orders/preview",
        headers=headers,
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["confirmation_id"]
    assert data["restaurant_id"]
    assert data["items"]
    assert float(data["subtotal"]) > 0
    assert data["within_budget"] is True
    assert data["requires_additional_confirmation"] is False
    assert data["expires_at"]


def test_order_preview_requires_authentication():
    response = client.post("/api/orders/preview")

    assert response.status_code in (401, 403)


def test_order_preview_rejects_missing_delivery_address():
    token_response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
    )
    assert token_response.status_code == 200

    headers = {
        "Authorization": f"Bearer {token_response.json()['access_token']}"
    }

    response = client.post(
        "/api/orders/preview",
        headers=headers,
    )

    assert response.status_code == 400
    assert "delivery address" in response.json()["detail"].lower()