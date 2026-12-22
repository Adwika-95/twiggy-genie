from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models import User
from app.schemas.cart import (
    AddCartItemRequest,
    CartItemResponse,
    CartResponse,
    UpdateCartItemRequest,
)
from app.services.cart_service import (
    add_item_to_cart,
    get_active_cart,
    get_cart_total,
    remove_cart_item,
    update_cart_item,
)

router = APIRouter(prefix="/cart", tags=["Cart"])


def build_cart_response(cart) -> CartResponse:
    return CartResponse(
        id=cart.id,
        restaurant_id=cart.restaurant_id,
        restaurant_name=cart.restaurant.name,
        items=[
            CartItemResponse.model_validate(item)
            for item in cart.items
        ],
        total=get_cart_total(cart),
        item_count=sum(item.quantity for item in cart.items),
    )


@router.get("", response_model=CartResponse)
def view_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = get_active_cart(db, current_user.id)

    if cart is None:
        raise HTTPException(status_code=404, detail="Your cart is empty.")

    return build_cart_response(cart)


@router.post("/items", response_model=CartResponse)
def add_cart_item(
    payload: AddCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = add_item_to_cart(
        db,
        current_user.id,
        payload.dish_id,
        payload.quantity,
    )
    return build_cart_response(cart)


@router.patch("/items/{item_id}", response_model=CartResponse)
def change_cart_item_quantity(
    item_id: int,
    payload: UpdateCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = update_cart_item(
        db,
        current_user.id,
        item_id,
        payload.quantity,
    )
    return build_cart_response(cart)


@router.delete("/items/{item_id}")
def delete_cart_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart = remove_cart_item(db, current_user.id, item_id)

    return {
        "message": "Item removed successfully.",
        "cart": build_cart_response(cart) if cart else None,
    }