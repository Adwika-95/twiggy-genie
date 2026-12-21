from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.restaurant import RestaurantResponse
from app.schemas.dish import DishResponse
from app.services.restaurant_service import (
    search_restaurants,
    get_restaurant_menu,
)

router = APIRouter(prefix="/restaurants", tags=["Restaurants"])


@router.get("", response_model=list[RestaurantResponse])
def list_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    is_open: bool | None = None,
    veg_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return search_restaurants(
        db=db,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        is_open=is_open,
        veg_only=veg_only,
        limit=limit,
        offset=offset,
    )


@router.get("/{restaurant_id}/menu", response_model=list[DishResponse])
def restaurant_menu(
    restaurant_id: str,
    veg_type: Literal["veg", "nonveg", "egg"] | None = None,
    jain_friendly: bool | None = None,
    max_price: float | None = Query(default=None, ge=0),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    db: Session = Depends(get_db),
):
    dishes = get_restaurant_menu(
        db=db,
        restaurant_id=restaurant_id,
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        max_price=max_price,
        max_spice=max_spice,
    )

    if dishes is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return dishes