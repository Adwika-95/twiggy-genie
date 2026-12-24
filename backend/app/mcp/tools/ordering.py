
from decimal import Decimal

from fastapi import HTTPException

from mcp.server.mcpserver import MCPServer

from app.database.session import SessionLocal
from app.models import User
from app.mcp.tools.restaurants import get_authenticated_user_id
from app.services.cart_service import (
    add_item_to_cart,
    get_active_cart,
    get_cart_total,
)
from app.services.order_service import (
    create_order_preview,
    place_order as place_order_service,
)
from app.services.order_tracking_service import (
    cancel_order as cancel_order_service,
    track_order as track_order_service,
)


def serialize_cart(cart) -> dict:
    """Convert the database cart into an MCP-friendly response."""

    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": cart.restaurant.name,
        "items": [
            {
                "item_id": item.id,
                "dish_id": item.dish_id,
                "dish_name": item.dish.name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
                "line_total": float(
                    item.unit_price * item.quantity
                ),
            }
            for item in cart.items
        ],
        "total": float(get_cart_total(cart)),
        "item_count": sum(
            item.quantity for item in cart.items
        ),
    }


def serialize_order(order) -> dict:
    """Convert a Pydantic order response into JSON-compatible data."""

    return order.model_dump(mode="json")


def register_ordering_tools(server: MCPServer) -> None:

    @server.tool(
        name="add_to_cart",
        description=(
            "Add a dish to the authenticated user's active cart. "
            "Dietary restrictions, allergens and restaurant availability "
            "are validated by the backend."
        ),
    )
    async def add_to_cart(
        dish_id: str,
        quantity: int = 1,
    ) -> dict:
        if not dish_id.strip():
            raise ValueError("Dish ID cannot be empty.")

        if quantity < 1 or quantity > 50:
            raise ValueError("Quantity must be between 1 and 50.")

        user_id = get_authenticated_user_id()

        with SessionLocal() as db:
            cart = add_item_to_cart(
                db=db,
                user_id=user_id,
                dish_id=dish_id,
                quantity=quantity,
            )

            return serialize_cart(cart)

    @server.tool(
        name="view_cart",
        description=(
            "View the authenticated user's active shopping cart, "
            "including dish names, quantities and total price."
        ),
    )
    async def view_cart() -> dict:
        user_id = get_authenticated_user_id()

        with SessionLocal() as db:
            cart = get_active_cart(db, user_id)

            if cart is None or not cart.items:
                return {
                    "status": "empty",
                    "message": "Your cart is empty.",
                    "items": [],
                    "total": 0.0,
                }

            return serialize_cart(cart)

    @server.tool(
        name="preview_order",
        description=(
            "Validate the authenticated user's active cart and generate "
            "a five-minute confirmation ID. Always show the returned "
            "items and total to the user before placing the order."
        ),
    )
    async def preview_order() -> dict:
        user_id = get_authenticated_user_id()

        with SessionLocal() as db:
            preview = create_order_preview(
                db=db,
                user_id=user_id,
            )

            return preview.model_dump(mode="json")

    @server.tool(
        name="place_order",
        description=(
            "Place an order using a valid confirmation ID returned by "
            "preview_order. Call only after the user explicitly agrees "
            "to the displayed order preview. For orders above INR 2000, "
            "the user must additionally confirm the large order."
        ),
    )
    async def place_order(
        confirmation_id: str,
        confirm_large_order: bool = False,
    ) -> dict:
        if not confirmation_id.strip():
            raise ValueError("Confirmation ID cannot be empty.")

        user_id = get_authenticated_user_id()

        with SessionLocal() as db:
            order = place_order_service(
                db=db,
                user_id=user_id,
                confirmation_id=confirmation_id,
                confirm_large_order=confirm_large_order,
            )

            return serialize_order(order)

    @server.tool(
        name="track_order",
        description=(
            "Track an order belonging to the authenticated user. "
            "Returns its current status, items and delivery details."
        ),
    )
    async def track_order(order_id: int) -> dict:
        if order_id < 1:
            raise ValueError("Order ID must be positive.")

        user_id = get_authenticated_user_id()

        with SessionLocal() as db:
            order = track_order_service(
                db=db,
                user_id=user_id,
                order_id=order_id,
            )

            return serialize_order(order)

    @server.tool(
        name="cancel_order",
        description=(
            "Cancel an eligible order belonging to the authenticated user. "
            "Orders that have entered the delivery stage cannot be cancelled."
        ),
    )
    async def cancel_order(order_id: int) -> dict:
        if order_id < 1:
            raise ValueError("Order ID must be positive.")

        user_id = get_authenticated_user_id()

        with SessionLocal() as db:
            order = cancel_order_service(
                db=db,
                user_id=user_id,
                order_id=order_id,
            )

            return serialize_order(order)
