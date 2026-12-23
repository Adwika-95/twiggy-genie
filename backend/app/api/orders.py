
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models import User
from app.schemas.order import (
    OrderPreviewResponse,
    OrderResponse,
    PlaceOrderRequest,
)
from app.services.order_service import (
    create_order_preview,
    place_order,
)
from app.services.order_tracking_service import (
    advance_order_status,
    cancel_order,
    track_order,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_order_preview(db, current_user.id)


@router.post("/place", response_model=OrderResponse)
def confirm_and_place_order(
    payload: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return place_order(
        db=db,
        user_id=current_user.id,
        confirmation_id=payload.confirmation_id,
        confirm_large_order=payload.confirm_large_order,
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order_status(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return track_order(db, current_user.id, order_id)


@router.post("/{order_id}/simulate", response_model=OrderResponse)
def simulate_order_progress(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return advance_order_status(db, current_user.id, order_id)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_user_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return cancel_order(db, current_user.id, order_id)
