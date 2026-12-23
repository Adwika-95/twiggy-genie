
from fastapi.testclient import TestClient

from app.main import app
from tests.test_order_preview_api import create_test_user

client = TestClient(app)


def create_placed_order():
    headers = create_test_user()

    preview_response = client.post(
        "/api/orders/preview",
        headers=headers,
    )
    assert preview_response.status_code == 200, preview_response.text

    confirmation_id = preview_response.json()["confirmation_id"]

    placement_response = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_id": confirmation_id},
    )
    assert placement_response.status_code == 200, placement_response.text

    return headers, placement_response.json()["id"]


def test_track_placed_order():
    headers, order_id = create_placed_order()

    response = client.get(
        f"/api/orders/{order_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == order_id
    assert response.json()["status"] == "placed"
    assert response.json()["items"]


def test_order_status_progression():
    headers, order_id = create_placed_order()

    expected_statuses = [
        "accepted",
        "preparing",
        "out_for_delivery",
        "delivered",
    ]

    for expected_status in expected_statuses:
        response = client.post(
            f"/api/orders/{order_id}/simulate",
            headers=headers,
        )

        assert response.status_code == 200, response.text
        assert response.json()["status"] == expected_status

    # A delivered order must not progress further.
    response = client.post(
        f"/api/orders/{order_id}/simulate",
        headers=headers,
    )
    assert response.status_code == 400


def test_cancel_placed_order():
    headers, order_id = create_placed_order()

    response = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cancel_after_delivery_stage_is_rejected():
    headers, order_id = create_placed_order()

    for _ in range(3):
        response = client.post(
            f"/api/orders/{order_id}/simulate",
            headers=headers,
        )
        assert response.status_code == 200

    response = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=headers,
    )

    assert response.status_code == 400


def test_user_cannot_track_another_users_order():
    owner_headers, order_id = create_placed_order()
    other_user_headers = create_test_user()

    response = client.get(
        f"/api/orders/{order_id}",
        headers=other_user_headers,
    )

    assert response.status_code == 404


def test_user_cannot_cancel_another_users_order():
    owner_headers, order_id = create_placed_order()
    other_user_headers = create_test_user()

    response = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=other_user_headers,
    )

    assert response.status_code == 404

    # Confirm the original owner still has an active placed order.
    owner_response = client.get(
        f"/api/orders/{order_id}",
        headers=owner_headers,
    )
    assert owner_response.status_code == 200
    assert owner_response.json()["status"] == "placed"
