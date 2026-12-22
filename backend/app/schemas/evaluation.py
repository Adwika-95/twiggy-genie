
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: Decimal = Field(default=Decimal("500"), ge=0)


class EvalTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    profile: EvalTokenRequest
