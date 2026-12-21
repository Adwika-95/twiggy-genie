
import json
from decimal import Decimal
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from app.database.session import SessionLocal
from app.models import Restaurant, Dish


# Locate the supplied dataset from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "twiggy_genie_v1"


def load_json(filename):
    file_path = DATA_DIR / filename

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def upsert_restaurants(session, records):
    rows = [
        {
            "id": item["id"],
            "name": item["name"],
            "city": item["city"],
            "cuisine": item["cuisine"],
            "description": item["description"],
            "lat": item["lat"],
            "lng": item["lng"],
            "rating": item["rating"],
            "open_hours": item["open_hours"],
            "is_open": item["is_open"],
            "price_band": item["price_band"],
        }
        for item in records
    ]

    statement = insert(Restaurant).values(rows)

    statement = statement.on_conflict_do_update(
        index_elements=["id"],
        set_={
            column: getattr(statement.excluded, column)
            for column in rows[0]
            if column != "id"
        },
    )

    session.execute(statement)


def upsert_dishes(session, records):
    rows = [
        {
            "id": item["id"],
            "restaurant_id": item["restaurant_id"],
            "name": item["name"],
            "veg_type": item["veg_type"],
            "jain_friendly": item["jain_friendly"],
            "spice_level": item["spice_level"],
            "allergens": item["allergens"],
            "price": Decimal(str(item["price"])),
            "prep_minutes": item["prep_minutes"],
            "rating": Decimal(str(item["rating"])),
        }
        for item in records
    ]

    statement = insert(Dish).values(rows)

    statement = statement.on_conflict_do_update(
        index_elements=["id"],
        set_={
            column: getattr(statement.excluded, column)
            for column in rows[0]
            if column != "id"
        },
    )

    session.execute(statement)


def main():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    print(f"Loaded {len(restaurants)} restaurant records.")
    print(f"Loaded {len(dishes)} dish records.")

    # Check that every dish references a supplied restaurant.
    restaurant_ids = {item["id"] for item in restaurants}

    invalid_dishes = [
        item for item in dishes
        if item["restaurant_id"] not in restaurant_ids
    ]

    if invalid_dishes:
        raise ValueError(
            f"{len(invalid_dishes)} dishes reference unknown restaurants."
        )

    session = SessionLocal()

    try:
        with session.begin():
            upsert_restaurants(session, restaurants)
            print("Restaurant records inserted or updated.")

            upsert_dishes(session, dishes)
            print("Dish records inserted or updated.")

        print("Dataset ingestion completed successfully.")

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()

    # Verify the final database counts.
    with SessionLocal() as verification_session:
        restaurant_count = verification_session.query(Restaurant).count()
        dish_count = verification_session.query(Dish).count()

        print("\nDatabase verification:")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")


if __name__ == "__main__":
    main()
