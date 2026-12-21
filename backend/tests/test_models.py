from app.database.session import Base
from app.models import User, UserProfile, Restaurant, Dish


def test_all_tables_registered():
    expected_tables = {
        "users",
        "user_profiles",
        "restaurants",
        "dishes",
    }

    assert expected_tables.issubset(Base.metadata.tables.keys())


def test_user_profile_relationship():
    assert User.profile.property.uselist is False
    assert UserProfile.user.property.back_populates == "profile"


def test_restaurant_dish_relationship():
    assert Restaurant.dishes.property.back_populates == "restaurant"
    assert Dish.restaurant.property.back_populates == "dishes"


def test_dish_has_restaurant_foreign_key():
    foreign_keys = Dish.__table__.c.restaurant_id.foreign_keys

    assert len(foreign_keys) == 1
    assert foreign_keys.pop().target_fullname == "restaurants.id"