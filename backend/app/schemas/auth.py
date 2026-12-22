
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    city: str = Field(min_length=2, max_length=100)
    diet: Literal["veg", "nonveg", "jain", "eggetarian"] = "veg"
    allergens: list[str] = Field(default_factory=list)
    budget: Decimal = Field(default=Decimal("500"), ge=0)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    diet: str
    allergens: list[str]
    city: str
    budget: Decimal
    delivery_address: str | None
    latitude: float | None
    longitude: float | None


class CurrentUserResponse(BaseModel):
    user: UserResponse
    profile: ProfileResponse


class ProfileUpdateRequest(BaseModel):
    city: str | None = Field(default=None, min_length=2, max_length=100)
    diet: Literal["veg", "nonveg", "jain", "eggetarian"] | None = None
    allergens: list[str] | None = None
    budget: Decimal | None = Field(default=None, ge=0)
    delivery_address: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
