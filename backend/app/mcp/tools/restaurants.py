
from decimal import Decimal

from mcp.server.mcpserver import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token

from app.database.session import SessionLocal
from app.services.restaurant_service import (
    search_restaurants as search_restaurants_service,
    get_restaurant_menu as get_restaurant_menu_service,
)


def get_authenticated_user_id() -> int:
    """Get the user ID from the SDK-verified bearer token."""

    access_token = get_access_token()

    if access_token is None or access_token.subject is None:
        raise PermissionError("Authentication is required.")

    return int(access_token.subject)


def register_restaurant_tools(server: MCPServer) -> None:

    @server.tool(
        name="search_restaurants",
        description=(
            "Search restaurants by city, cuisine, minimum rating, "
            "open status and vegetarian availability."
        ),
    )
    async def search_restaurants(
        city: str | None = None,
        cuisine: str | None = None,
        min_rating: float | None = None,
        is_open: bool | None = None,
        veg_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        """Find restaurants matching the supplied filters."""

        get_authenticated_user_id()

        if limit < 1 or limit > 50:
            raise ValueError("Limit must be between 1 and 50.")

        if offset < 0:
            raise ValueError("Offset cannot be negative.")

        if min_rating is not None and not 0 <= min_rating <= 5:
            raise ValueError("Minimum rating must be between 0 and 5.")

        with SessionLocal() as db:
            restaurants = search_restaurants_service(
                db=db,
                city=city,
                cuisine=cuisine,
                min_rating=min_rating,
                is_open=is_open,
                veg_only=veg_only,
                limit=limit,
                offset=offset,
            )

            results = [
                {
                    "id": restaurant.id,
                    "name": restaurant.name,
                    "city": restaurant.city,
                    "cuisine": restaurant.cuisine,
                    "description": restaurant.description,
                    "rating": restaurant.rating,
                    "is_open": restaurant.is_open,
                    "price_band": restaurant.price_band,
                }
                for restaurant in restaurants
            ]

        return {
            "count": len(results),
            "restaurants": results,
        }

    @server.tool(
        name="get_menu",
        description=(
            "Get a restaurant's menu. Supports vegetarian type, "
            "Jain-friendly, maximum price and maximum spice filters."
        ),
    )
    async def get_menu(
        restaurant_id: str,
        veg_type: str | None = None,
        jain_friendly: bool | None = None,
        max_price: float | None = None,
        max_spice: int | None = None,
    ) -> dict:
        """Retrieve a restaurant menu with optional filters."""

        get_authenticated_user_id()

        if veg_type is not None:
            veg_type = veg_type.strip().lower()

            if veg_type not in {"veg", "nonveg", "egg"}:
                raise ValueError(
                    "veg_type must be veg, nonveg or egg."
                )

        if max_price is not None and max_price < 0:
            raise ValueError("Maximum price cannot be negative.")

        if max_spice is not None and not 0 <= max_spice <= 5:
            raise ValueError("Maximum spice must be between 0 and 5.")

        with SessionLocal() as db:
            dishes = get_restaurant_menu_service(
                db=db,
                restaurant_id=restaurant_id,
                veg_type=veg_type,
                jain_friendly=jain_friendly,
                max_price=max_price,
                max_spice=max_spice,
            )

            if dishes is None:
                return {
                    "found": False,
                    "message": "Restaurant not found.",
                    "dishes": [],
                }

            results = [
                {
                    "id": dish.id,
                    "restaurant_id": dish.restaurant_id,
                    "name": dish.name,
                    "veg_type": dish.veg_type,
                    "jain_friendly": dish.jain_friendly,
                    "spice_level": dish.spice_level,
                    "allergens": dish.allergens or [],
                    "price": float(
                        Decimal(str(dish.price))
                    ),
                    "prep_minutes": dish.prep_minutes,
                    "rating": float(dish.rating),
                }
                for dish in dishes
            ]

        return {
            "found": True,
            "restaurant_id": restaurant_id,
            "count": len(results),
            "dishes": results,
        }
