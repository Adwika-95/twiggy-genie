from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Order
from app.schemas.order import OrderResponse


ORDER_STATUSES = [
    "placed",
    "accepted",
    "preparing",
    "out_for_delivery",
    "delivered",
]

CANCELLABLE_STATUSES = {
    "placed",
    "accepted",
    "preparing",
}


def build_order_response(order: Order) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        status=order.status,
        total_amount=order.total_amount,
        delivery_address=order.delivery_address,
        city=order.city,
        items=[
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
            }
            for item in order.items
        ],
        created_at=order.created_at,
    )


def get_user_order(
    db: Session,
    user_id: int,
    order_id: int,
) -> Order:
    query = (
        select(Order)
        .options(selectinload(Order.items))
        .where(
            Order.id == order_id,
            Order.user_id == user_id,
        )
    )

    order = db.scalar(query)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    return order


def track_order(
    db: Session,
    user_id: int,
    order_id: int,
) -> OrderResponse:
    order = get_user_order(db, user_id, order_id)
    return build_order_response(order)


def advance_order_status(
    db: Session,
    user_id: int,
    order_id: int,
) -> OrderResponse:
    try:
        query = (
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == user_id,
            )
            .with_for_update()
        )

        order = db.scalar(query)

        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found.",
            )

        if order.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A cancelled order cannot progress.",
            )

        if order.status == "delivered":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This order has already been delivered.",
            )

        current_index = ORDER_STATUSES.index(order.status)
        order.status = ORDER_STATUSES[current_index + 1]

        db.commit()

        return track_order(db, user_id, order_id)

    except Exception:
        db.rollback()
        raise


def cancel_order(
    db: Session,
    user_id: int,
    order_id: int,
) -> OrderResponse:
    try:
        query = (
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == user_id,
            )
            .with_for_update()
        )

        order = db.scalar(query)

        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found.",
            )

        if order.status not in CANCELLABLE_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "This order can no longer be cancelled "
                    "because it has entered the delivery stage "
                    "or has already been completed."
                ),
            )

        order.status = "cancelled"

        db.commit()

        return track_order(db, user_id, order_id)

    except Exception:
        db.rollback()
        raise