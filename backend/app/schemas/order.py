
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class OrderPreviewItem(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    expires_at: datetime

    restaurant_id: str
    restaurant_name: str

    items: list[OrderPreviewItem]

    subtotal: Decimal
    budget: Decimal
    within_budget: bool

    requires_additional_confirmation: bool
    message: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirm_large_order: bool = False


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str | None
    dish_name: str
    quantity: int
    unit_price: Decimal


class OrderResponse(BaseModel):
    id: int
    restaurant_id: str
    status: str
    total_amount: Decimal
    delivery_address: str
    city: str
    items: list[OrderItemResponse]
    created_at: datetime
