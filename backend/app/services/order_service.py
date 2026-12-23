
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Cart,
    CartItem,
    Dish,
    Order,
    OrderConfirmation,
    OrderItem,
    Restaurant,
    UserProfile,
)
from app.schemas.order import (
    OrderPreviewItem,
    OrderPreviewResponse,
    OrderResponse,
)

CONFIRMATION_EXPIRY_MINUTES = 5
LARGE_ORDER_THRESHOLD = Decimal("2000.00")


def validate_dish_for_profile(dish: Dish, profile: UserProfile) -> None:
    """Reject dishes that violate the user's dietary preferences."""

    diet = profile.diet.lower()

    if diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{dish.name} does not satisfy your vegetarian preference.",
        )

    if diet == "jain":
        if dish.veg_type != "veg" or not dish.jain_friendly:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{dish.name} is not suitable for your Jain preference.",
            )

    if diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{dish.name} does not satisfy your eggetarian preference.",
        )

    user_allergens = {
        str(allergen).strip().casefold()
        for allergen in (profile.allergens or [])
    }

    dish_allergens = {
        str(allergen).strip().casefold()
        for allergen in (dish.allergens or [])
    }

    conflicting_allergens = user_allergens.intersection(dish_allergens)

    if conflicting_allergens:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"{dish.name} contains an allergen in your profile: "
                f"{', '.join(sorted(conflicting_allergens))}."
            ),
        )


def create_order_preview(
    db: Session,
    user_id: int,
) -> OrderPreviewResponse:
    """Validate an active cart and create a short-lived order confirmation."""

    profile = db.get(UserProfile, user_id)

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your user profile is incomplete.",
        )

    if not profile.delivery_address or not profile.delivery_address.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please add a delivery address before previewing your order.",
        )

    cart_query = (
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

    cart = db.scalar(cart_query)

    if cart is None or not cart.items:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Your cart is empty.",
        )

    restaurant = cart.restaurant

    if not restaurant.is_open:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This restaurant is currently closed.",
        )

    if restaurant.city.strip().casefold() != profile.city.strip().casefold():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This restaurant is not available in your selected city.",
        )

    preview_items = []
    subtotal = Decimal("0.00")

    for cart_item in cart.items:
        dish = cart_item.dish

        if dish is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A dish in your cart is no longer available.",
            )

        if dish.restaurant_id != restaurant.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Your cart contains an invalid restaurant item.",
            )

        validate_dish_for_profile(dish, profile)

        if cart_item.unit_price != dish.price:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"The price of {dish.name} has changed. "
                    "Please remove and add it again to refresh your cart."
                ),
            )

        line_total = cart_item.unit_price * cart_item.quantity
        subtotal += line_total

        preview_items.append(
            OrderPreviewItem(
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                line_total=line_total,
            )
        )

    if subtotal > profile.budget:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Your cart total is INR {subtotal}, which exceeds "
                f"your current budget of INR {profile.budget}. "
                "Update your budget or modify your cart."
            ),
        )

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
    confirmation_id = str(uuid4())

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user_id,
        cart_id=cart.id,
        cart_updated_at=cart.updated_at,
        total_amount=subtotal,
        expires_at=expires_at,
    )

    try:
        db.add(confirmation)
        db.commit()
    except Exception:
        db.rollback()
        raise

    requires_additional_confirmation = subtotal > LARGE_ORDER_THRESHOLD

    if requires_additional_confirmation:
        message = (
            "Your order preview is ready. The total exceeds INR 2,000, "
            "so additional explicit confirmation will be required."
        )
    else:
        message = (
            "Your order preview is ready. Review the items and total "
            "before confirming."
        )

    return OrderPreviewResponse(
        confirmation_id=confirmation_id,
        expires_at=expires_at,
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        items=preview_items,
        subtotal=subtotal,
        budget=profile.budget,
        within_budget=subtotal <= profile.budget,
        requires_additional_confirmation=requires_additional_confirmation,
        message=message,
    )


def _make_utc_aware(value: datetime) -> datetime:
    """Normalize database timestamps before comparing them."""

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def place_order(
    db: Session,
    user_id: int,
    confirmation_id: str,
    confirm_large_order: bool = False,
) -> OrderResponse:
    """Place an order using a valid, unused preview confirmation."""

    try:
        # Lock the confirmation so it cannot be consumed twice concurrently.
        confirmation_query = (
            select(OrderConfirmation)
            .where(
                OrderConfirmation.confirmation_id == confirmation_id,
                OrderConfirmation.user_id == user_id,
            )
            .with_for_update()
        )

        confirmation = db.scalar(confirmation_query)

        if confirmation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid confirmation ID.",
            )

        if confirmation.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This confirmation has already been used.",
            )

        now = datetime.now(timezone.utc)

        if _make_utc_aware(confirmation.expires_at) <= now:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Your confirmation has expired. Please preview your order again.",
            )

        if (
            confirmation.total_amount > LARGE_ORDER_THRESHOLD
            and not confirm_large_order
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This order exceeds INR 2,000. Explicit additional confirmation is required.",
            )

        profile = db.get(UserProfile, user_id)

        if profile is None or not profile.delivery_address:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Your delivery profile is incomplete.",
            )

        cart_query = (
            select(Cart)
            .options(
                selectinload(Cart.items).selectinload(CartItem.dish),
                selectinload(Cart.restaurant),
            )
            .where(
                Cart.id == confirmation.cart_id,
                Cart.user_id == user_id,
                Cart.status == "active",
            )
            .with_for_update()
        )

        cart = db.scalar(cart_query)

        if cart is None or not cart.items:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Your cart is no longer available. Please create a new preview.",
            )

        if cart.updated_at != confirmation.cart_updated_at:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Your cart changed after preview. Please preview your order again.",
            )

        restaurant = cart.restaurant

        if not restaurant.is_open:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This restaurant is currently closed.",
            )

        if restaurant.city.strip().casefold() != profile.city.strip().casefold():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This restaurant is not available in your selected city.",
            )

        subtotal = Decimal("0.00")
        order_items = []

        for cart_item in cart.items:
            dish = cart_item.dish

            if dish is None or dish.restaurant_id != restaurant.id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A dish in your cart is no longer available.",
                )

            validate_dish_for_profile(dish, profile)

            if cart_item.unit_price != dish.price:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"The price of {dish.name} has changed. Please preview again.",
                )

            line_total = cart_item.unit_price * cart_item.quantity
            subtotal += line_total

            order_items.append(
                OrderItem(
                    dish_id=dish.id,
                    dish_name=dish.name,
                    quantity=cart_item.quantity,
                    unit_price=cart_item.unit_price,
                )
            )

        if subtotal != confirmation.total_amount:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The order total changed after preview. Please preview again.",
            )

        if subtotal > profile.budget:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Your order exceeds your current budget.",
            )

        order = Order(
            user_id=user_id,
            restaurant_id=restaurant.id,
            status="placed",
            total_amount=subtotal,
            delivery_address=profile.delivery_address,
            city=profile.city,
            items=order_items,
        )

        db.add(order)

        # Consume the confirmation and close the cart in the same transaction.
        confirmation.used_at = now
        cart.status = "ordered"
        cart.updated_at = func.now()

        db.flush()
        order_id = order.id
        db.commit()

        saved_order_query = (
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id, Order.user_id == user_id)
        )

        saved_order = db.scalar(saved_order_query)

        if saved_order is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Order was placed but could not be retrieved.",
            )

        return OrderResponse(
            id=saved_order.id,
            restaurant_id=saved_order.restaurant_id,
            status=saved_order.status,
            total_amount=saved_order.total_amount,
            delivery_address=saved_order.delivery_address,
            city=saved_order.city,
            items=[
                {
                    "dish_id": item.dish_id,
                    "dish_name": item.dish_name,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                }
                for item in saved_order.items
            ],
            created_at=saved_order.created_at,
        )

    except Exception:
        db.rollback()
        raise
