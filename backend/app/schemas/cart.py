from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dish_id: str
    quantity: int
    unit_price: Decimal


class CartResponse(BaseModel):
    id: int
    restaurant_id: str
    restaurant_name: str
    items: list[CartItemResponse]
    total: Decimal
    item_count: int