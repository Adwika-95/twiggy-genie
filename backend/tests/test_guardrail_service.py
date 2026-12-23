
import pytest
from fastapi import HTTPException

from app.models import Dish, UserProfile
from app.services.guardrail_service import validate_dish_for_profile


def make_profile(diet="veg", allergens=None):
    return UserProfile(
        user_id=1,
        diet=diet,
        allergens=allergens or [],
        city="Chennai",
        budget=500,
    )


def make_dish(veg_type="veg", jain_friendly=False, allergens=None):
    return Dish(
        id="test-dish",
        restaurant_id="test-restaurant",
        name="Test Dish",
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        spice_level="medium",
        allergens=allergens or [],
        price=150,
        prep_minutes=20,
        rating=4.5,
    )


def test_vegetarian_user_rejects_egg_dish():
    with pytest.raises(HTTPException) as error:
        validate_dish_for_profile(
            make_dish(veg_type="egg"),
            make_profile(diet="veg"),
        )

    assert error.value.status_code == 400


def test_vegetarian_user_rejects_nonveg_dish():
    with pytest.raises(HTTPException) as error:
        validate_dish_for_profile(
            make_dish(veg_type="nonveg"),
            make_profile(diet="veg"),
        )

    assert error.value.status_code == 400


def test_jain_user_rejects_non_jain_vegetarian_dish():
    with pytest.raises(HTTPException) as error:
        validate_dish_for_profile(
            make_dish(veg_type="veg", jain_friendly=False),
            make_profile(diet="jain"),
        )

    assert error.value.status_code == 400


def test_jain_user_accepts_jain_friendly_dish():
    dish = make_dish(veg_type="veg", jain_friendly=True)

    result = validate_dish_for_profile(
        dish,
        make_profile(diet="jain"),
    )

    assert result is None


def test_eggetarian_user_accepts_egg_dish():
    dish = make_dish(veg_type="egg")

    result = validate_dish_for_profile(
        dish,
        make_profile(diet="eggetarian"),
    )

    assert result is None


def test_eggetarian_user_rejects_nonveg_dish():
    with pytest.raises(HTTPException) as error:
        validate_dish_for_profile(
            make_dish(veg_type="nonveg"),
            make_profile(diet="eggetarian"),
        )

    assert error.value.status_code == 400


def test_nonveg_user_accepts_all_dietary_categories():
    for veg_type in ["veg", "egg", "nonveg"]:
        result = validate_dish_for_profile(
            make_dish(veg_type=veg_type),
            make_profile(diet="nonveg"),
        )

        assert result is None


def test_allergen_matching_is_case_insensitive():
    with pytest.raises(HTTPException) as error:
        validate_dish_for_profile(
            make_dish(allergens=["PeAnUt"]),
            make_profile(allergens=["peanut"]),
        )

    assert error.value.status_code == 400


def test_dish_without_user_allergens_is_accepted():
    dish = make_dish(allergens=["dairy"])

    result = validate_dish_for_profile(
        dish,
        make_profile(allergens=["peanut"]),
    )

    assert result is None


def test_dish_with_multiple_conflicting_allergens_is_rejected():
    with pytest.raises(HTTPException) as error:
        validate_dish_for_profile(
            make_dish(allergens=["peanut", "soy"]),
            make_profile(allergens=["peanut", "soy"]),
        )

    assert error.value.status_code == 400
