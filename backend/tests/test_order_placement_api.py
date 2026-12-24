
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database.session import SessionLocal
from app.models import Dish, OrderConfirmation, Restaurant, UserProfile


client = TestClient(app)


def create_test_order(budget=5000, quantity=1):
    """Create an authenticated evaluation user with a populated cart."""

    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": budget,
        },
    )
    assert response.status_code == 200, response.text

    data = response.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    user_id = data["user_id"]

    with SessionLocal() as db:
        profile = db.get(UserProfile, user_id)
        assert profile is not None
        profile.delivery_address = "Test Address, Chennai"

        restaurant_query = (
            select(Restaurant)
            .where(
                Restaurant.city.ilike("Chennai"),
                Restaurant.is_open.is_(True),
            )
            .limit(1)
        )
        restaurant = db.scalar(restaurant_query)
        assert restaurant is not None

        dish_query = (
            select(Dish)
            .where(
                Dish.restaurant_id == restaurant.id,
                Dish.veg_type == "veg",
                Dish.price >= Decimal("100"),
                Dish.price <= Decimal("1000"),
            )
            .limit(1)
        )
        dish = db.scalar(dish_query)
        assert dish is not None

        dish_id = dish.id
        dish_price = dish.price

        db.commit()

    cart_response = client.post(
        "/api/cart/items",
        json={
            "dish_id": dish_id,
            "quantity": quantity,
        },
        headers=headers,
    )
    assert cart_response.status_code == 200, cart_response.text

    return headers, dish_price


def create_preview(headers):
    response = client.post(
        "/api/orders/preview",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def place_order(headers, confirmation_id, confirm_large_order=False):
    return client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirm_large_order": confirm_large_order,
        },
        headers=headers,
    )


def test_large_order_requires_additional_confirmation():
    # Choose enough items to exceed ₹2,000 while staying within the budget.
    headers, dish_price = create_test_order(
        budget=5000,
        quantity=int(Decimal("2000") // Decimal("100")) + 1,
    )

    # Increase quantity if the selected dish price requires it.
    quantity = int(Decimal("2000") // dish_price) + 1

    cart_response = client.get("/api/cart", headers=headers)
    assert cart_response.status_code == 200

    cart_item = cart_response.json()["items"][0]

    update_response = client.patch(
        f"/api/cart/items/{cart_item['id']}",
        json={"quantity": quantity},
        headers=headers,
    )
    assert update_response.status_code == 200, update_response.text

    preview = create_preview(headers)

    assert Decimal(str(preview["subtotal"])) > Decimal("2000")
    assert preview["requires_additional_confirmation"] is True

    response = place_order(headers, preview["confirmation_id"])

    assert response.status_code == 400
    assert "confirmation" in response.json()["detail"].lower()


def test_large_order_succeeds_with_explicit_confirmation():
    headers, dish_price = create_test_order(
        budget=5000,
        quantity=1,
    )

    quantity = int(Decimal("2000") // dish_price) + 1

    cart_response = client.get("/api/cart", headers=headers)
    assert cart_response.status_code == 200

    cart_item = cart_response.json()["items"][0]

    update_response = client.patch(
        f"/api/cart/items/{cart_item['id']}",
        json={"quantity": quantity},
        headers=headers,
    )
    assert update_response.status_code == 200, update_response.text

    preview = create_preview(headers)

    assert preview["requires_additional_confirmation"] is True

    response = place_order(
        headers,
        preview["confirmation_id"],
        confirm_large_order=True,
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "placed"


def test_expired_confirmation_is_rejected():
    headers, _ = create_test_order()
    preview = create_preview(headers)

    with SessionLocal() as db:
        confirmation = db.scalar(
            select(OrderConfirmation).where(
                OrderConfirmation.confirmation_id
                == preview["confirmation_id"]
            )
        )
        assert confirmation is not None

        confirmation.expires_at = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        )
        db.commit()

    response = place_order(headers, preview["confirmation_id"])

    assert response.status_code == 410


def test_confirmation_cannot_be_reused():
    headers, _ = create_test_order()
    preview = create_preview(headers)

    first_response = place_order(
        headers,
        preview["confirmation_id"],
    )
    assert first_response.status_code == 200, first_response.text

    second_response = place_order(
        headers,
        preview["confirmation_id"],
    )

    assert second_response.status_code == 409


def test_order_preview_rejects_budget_exceeded_cart():
    headers, _ = create_test_order(
        budget=500,
        quantity=6,
    )

    response = client.post(
        "/api/orders/preview",
        headers=headers,
    )

    assert response.status_code == 400
    assert "budget" in response.json()["detail"].lower()
