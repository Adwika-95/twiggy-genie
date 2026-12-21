
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_restaurant_search():
    response = client.get("/api/restaurants?city=Chennai")

    assert response.status_code == 200

    restaurants = response.json()

    assert isinstance(restaurants, list)
    assert len(restaurants) > 0

    for restaurant in restaurants:
        assert restaurant["city"].lower() == "chennai"


def test_restaurant_search_limit():
    response = client.get("/api/restaurants?limit=5")

    assert response.status_code == 200
    assert len(response.json()) <= 5


def test_restaurant_menu():
    # Retrieve an actual restaurant from the database.
    restaurants_response = client.get("/api/restaurants?limit=1")

    assert restaurants_response.status_code == 200

    restaurants = restaurants_response.json()
    assert len(restaurants) > 0

    restaurant_id = restaurants[0]["id"]

    response = client.get(
        f"/api/restaurants/{restaurant_id}/menu"
    )

    assert response.status_code == 200

    dishes = response.json()

    assert isinstance(dishes, list)

    for dish in dishes:
        assert dish["restaurant_id"] == restaurant_id


def test_vegetarian_menu_filter():
    restaurants = client.get("/api/restaurants?limit=1").json()
    restaurant_id = restaurants[0]["id"]

    response = client.get(
        f"/api/restaurants/{restaurant_id}/menu?veg_type=veg"
    )

    assert response.status_code == 200

    for dish in response.json():
        assert dish["veg_type"] == "veg"


def test_nonexistent_restaurant():
    response = client.get("/api/restaurants/INVALID_ID/menu")

    assert response.status_code == 404
