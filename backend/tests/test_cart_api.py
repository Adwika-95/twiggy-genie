
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database.session import SessionLocal
from app.models import Cart, Dish, Restaurant

client = TestClient(app)


def create_test_token():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": [],
            "city": "Chennai",
            "budget": 500,
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def get_open_dish_id():
    with SessionLocal() as db:
        dish = db.scalar(
            select(Dish)
            .join(Restaurant, Dish.restaurant_id == Restaurant.id)
            .where(Restaurant.is_open.is_(True))
            .limit(1)
        )

        assert dish is not None, "No dish from an open restaurant was found."
        return dish.id


def get_cart_updated_at(cart_id):
    with SessionLocal() as db:
        cart = db.get(Cart, cart_id)
        assert cart is not None
        return cart.updated_at


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_empty_cart_returns_404():
    token = create_test_token()

    response = client.get(
        "/api/cart",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


def test_add_item_and_view_cart():
    token = create_test_token()
    dish_id = get_open_dish_id()
    headers = auth_headers(token)

    add_response = client.post(
        "/api/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": 2},
    )

    assert add_response.status_code == 200

    cart = add_response.json()

    assert cart["id"] > 0
    assert cart["restaurant_id"]
    assert cart["restaurant_name"]
    assert cart["item_count"] == 2
    assert len(cart["items"]) == 1
    assert cart["items"][0]["dish_id"] == dish_id
    assert cart["items"][0]["quantity"] == 2

    view_response = client.get(
        "/api/cart",
        headers=headers,
    )

    assert view_response.status_code == 200
    assert view_response.json()["id"] == cart["id"]


def test_adding_same_dish_increases_quantity():
    token = create_test_token()
    dish_id = get_open_dish_id()
    headers = auth_headers(token)

    first_response = client.post(
        "/api/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": 2},
    )

    assert first_response.status_code == 200

    second_response = client.post(
        "/api/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": 3},
    )

    assert second_response.status_code == 200

    cart = second_response.json()

    assert len(cart["items"]) == 1
    assert cart["items"][0]["quantity"] == 5
    assert cart["item_count"] == 5


def test_update_cart_item_quantity():
    token = create_test_token()
    dish_id = get_open_dish_id()
    headers = auth_headers(token)

    add_response = client.post(
        "/api/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": 2},
    )

    item_id = add_response.json()["items"][0]["id"]

    update_response = client.patch(
        f"/api/cart/items/{item_id}",
        headers=headers,
        json={"quantity": 4},
    )

    assert update_response.status_code == 200
    assert update_response.json()["items"][0]["quantity"] == 4
    assert update_response.json()["item_count"] == 4


def test_remove_last_item_clears_active_cart():
    token = create_test_token()
    dish_id = get_open_dish_id()
    headers = auth_headers(token)

    add_response = client.post(
        "/api/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": 1},
    )

    item_id = add_response.json()["items"][0]["id"]

    delete_response = client.delete(
        f"/api/cart/items/{item_id}",
        headers=headers,
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["cart"] is None

    view_response = client.get(
        "/api/cart",
        headers=headers,
    )

    assert view_response.status_code == 404


def test_users_cannot_access_each_others_carts():
    first_token = create_test_token()
    second_token = create_test_token()
    dish_id = get_open_dish_id()

    first_headers = auth_headers(first_token)
    second_headers = auth_headers(second_token)

    add_response = client.post(
        "/api/cart/items",
        headers=first_headers,
        json={"dish_id": dish_id, "quantity": 1},
    )

    assert add_response.status_code == 200

    item_id = add_response.json()["items"][0]["id"]

    other_user_cart = client.get(
        "/api/cart",
        headers=second_headers,
    )

    assert other_user_cart.status_code == 404

    other_user_update = client.patch(
        f"/api/cart/items/{item_id}",
        headers=second_headers,
        json={"quantity": 5},
    )

    assert other_user_update.status_code == 404


def test_cart_updated_at_changes_when_cart_is_modified():
    token = create_test_token()
    dish_id = get_open_dish_id()
    headers = auth_headers(token)

    # First modification: add an item.
    add_response = client.post(
        "/api/cart/items",
        headers=headers,
        json={"dish_id": dish_id, "quantity": 1},
    )

    assert add_response.status_code == 200

    cart_id = add_response.json()["id"]
    item_id = add_response.json()["items"][0]["id"]

    timestamp_after_add = get_cart_updated_at(cart_id)
    assert timestamp_after_add is not None

    # Second modification: update its quantity.
    update_response = client.patch(
        f"/api/cart/items/{item_id}",
        headers=headers,
        json={"quantity": 3},
    )

    assert update_response.status_code == 200

    timestamp_after_update = get_cart_updated_at(cart_id)

    assert timestamp_after_update > timestamp_after_add

    # Third modification: remove the item.
    delete_response = client.delete(
        f"/api/cart/items/{item_id}",
        headers=headers,
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["cart"] is None

    timestamp_after_remove = get_cart_updated_at(cart_id)

    assert timestamp_after_remove > timestamp_after_update

    # The empty cart should no longer be active.
    with SessionLocal() as db:
        cart = db.get(Cart, cart_id)
        assert cart.status == "abandoned"
