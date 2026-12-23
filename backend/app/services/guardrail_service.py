
from fastapi import HTTPException, status

from app.models import Dish, UserProfile


def validate_dish_for_profile(
    dish: Dish,
    profile: UserProfile,
) -> None:
    """
    Enforce dietary preferences and allergen restrictions.

    This validation runs on the backend, independently of the AI agent.
    """

    diet = profile.diet.strip().lower()
    veg_type = dish.veg_type.strip().lower()

    # 1. Vegetarian users can only order vegetarian dishes.
    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"{dish.name} does not satisfy your vegetarian preference."
            ),
        )

    # 2. Jain users need vegetarian and Jain-friendly dishes.
    if diet == "jain":
        if veg_type != "veg" or not dish.jain_friendly:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"{dish.name} is not suitable for your Jain preference."
                ),
            )

    # 3. Eggetarian users can eat vegetarian and egg dishes.
    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"{dish.name} does not satisfy your eggetarian preference."
            ),
        )

    # 4. Non-vegetarian users can order all three dish types.

    # 5. Reject dishes containing any declared user allergen.
    user_allergens = {
        str(allergen).strip().casefold()
        for allergen in (profile.allergens or [])
    }

    dish_allergens = {
        str(allergen).strip().casefold()
        for allergen in (dish.allergens or [])
    }

    conflicting_allergens = user_allergens.intersection(
        dish_allergens
    )

    if conflicting_allergens:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"{dish.name} contains an allergen in your profile: "
                f"{', '.join(sorted(conflicting_allergens))}."
            ),
        )
