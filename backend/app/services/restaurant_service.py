from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import Restaurant, Dish


def search_restaurants(
    db: Session,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    is_open: bool | None = None,
    veg_only: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    query = select(Restaurant)

    if city:
        query = query.where(Restaurant.city.ilike(city))

    if cuisine:
        query = query.where(Restaurant.cuisine.ilike(cuisine))

    if min_rating is not None:
        query = query.where(Restaurant.rating >= min_rating)

    if is_open is not None:
        query = query.where(Restaurant.is_open == is_open)

    if veg_only:
        has_veg_dish = exists(
            select(Dish.id).where(
                Dish.restaurant_id == Restaurant.id,
                Dish.veg_type == "veg",
            )
        )
        query = query.where(has_veg_dish)

    query = (
        query.order_by(Restaurant.rating.desc())
        .offset(offset)
        .limit(limit)
    )

    return db.scalars(query).all()


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    veg_type: str | None = None,
    jain_friendly: bool | None = None,
    max_price: float | None = None,
    max_spice: int | None = None,
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        return None

    query = select(Dish).where(
        Dish.restaurant_id == restaurant_id
    )

    if veg_type:
        query = query.where(Dish.veg_type == veg_type)

    if jain_friendly is not None:
        query = query.where(Dish.jain_friendly == jain_friendly)

    if max_price is not None:
        query = query.where(Dish.price <= max_price)

    if max_spice is not None:
        query = query.where(Dish.spice_level <= max_spice)

    query = query.order_by(Dish.rating.desc())

    return db.scalars(query).all()