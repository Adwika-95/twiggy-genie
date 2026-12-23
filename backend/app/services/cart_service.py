
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Cart, CartItem, Dish, Restaurant, UserProfile
from app.services.guardrail_service import validate_dish_for_profile


def get_active_cart(db: Session, user_id: int):
    query = (
        select(Cart)
        .options(
            selectinload(Cart.items).selectinload(CartItem.dish),
            selectinload(Cart.restaurant),
        )
        .where(
            Cart.user_id == user_id,
            Cart.status == "active",
        )
    )
    return db.scalar(query)


def add_item_to_cart(
    db: Session,
    user_id: int,
    dish_id: str,
    quantity: int,
):
    dish = db.get(Dish, dish_id)

    if dish is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dish not found.",
        )

    # Load the user's dietary and allergen preferences.
    profile = db.get(UserProfile, user_id)

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your user profile is incomplete.",
        )

    # Enforce dietary and allergen restrictions before adding the dish.
    validate_dish_for_profile(dish, profile)

    restaurant = db.get(Restaurant, dish.restaurant_id)

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This restaurant is currently closed.",
        )

    cart = get_active_cart(db, user_id)

    if cart and cart.restaurant_id != dish.restaurant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Your cart already contains items from another restaurant. "
                "Clear it before switching restaurants."
            ),
        )

    if cart is None:
        cart = Cart(
            user_id=user_id,
            restaurant_id=dish.restaurant_id,
            status="active",
        )
        db.add(cart)
        db.flush()

    existing_item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
    )

    new_quantity = (
        existing_item.quantity + quantity
        if existing_item
        else quantity
    )

    if new_quantity > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum quantity per dish is 50.",
        )

    if existing_item:
        existing_item.quantity = new_quantity
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity,
                unit_price=dish.price,
            )
        )

    # Update the parent cart whenever its contents change.
    cart.updated_at = func.now()

    db.commit()
    return get_active_cart(db, user_id)


def get_cart_total(cart: Cart) -> Decimal:
    return sum(
        (
            item.unit_price * item.quantity
            for item in cart.items
        ),
        start=Decimal("0.00"),
    )


def update_cart_item(
    db: Session,
    user_id: int,
    item_id: int,
    quantity: int,
):
    cart = get_active_cart(db, user_id)

    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active cart not found.",
        )

    item = db.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found.",
        )

    item.quantity = quantity
    cart.updated_at = func.now()

    db.commit()

    return get_active_cart(db, user_id)


def remove_cart_item(
    db: Session,
    user_id: int,
    item_id: int,
):
    cart = get_active_cart(db, user_id)

    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active cart not found.",
        )

    item = db.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found.",
        )

    db.delete(item)
    db.flush()

    remaining_item = db.scalar(
        select(CartItem.id)
        .where(CartItem.cart_id == cart.id)
        .limit(1)
    )

    if remaining_item is None:
        cart.status = "abandoned"

    cart.updated_at = func.now()

    db.commit()

    return get_active_cart(db, user_id)
