
import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "twiggy_genie_v1"


def load_json(filename):
    with (DATA_DIR / filename).open("r", encoding="utf-8") as file:
        return json.load(file)


def check_unique_ids(records, label):
    ids = [record["id"] for record in records]
    duplicates = [
        item for item, count in Counter(ids).items()
        if count > 1
    ]

    print(f"{label}: {len(ids)} records")
    print(f"  Unique IDs: {len(set(ids))}")
    print(f"  Duplicate IDs: {duplicates[:10]}")

    return len(ids) == len(set(ids))


def check_required_fields(records, fields, label):
    problems = []

    for index, record in enumerate(records):
        for field in fields:
            if field not in record or record[field] is None:
                problems.append((index, field))

    print(f"{label} missing required values: {len(problems)}")

    if problems:
        print("  Examples:", problems[:10])

    return len(problems) == 0


def main():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")
    intents = load_json("intents.json")

    print("=" * 60)
    print("TWIGGY GENIE - DATA QUALITY VALIDATION")
    print("=" * 60)

    # 1. Check IDs
    print("\n1. ID VALIDATION")

    restaurant_ids_ok = check_unique_ids(restaurants, "Restaurants")
    dish_ids_ok = check_unique_ids(dishes, "Dishes")
    intent_ids_ok = check_unique_ids(intents, "Intents")

    # 2. Check required fields
    print("\n2. REQUIRED FIELD VALIDATION")

    restaurant_fields = [
        "id", "name", "city", "cuisine", "description",
        "lat", "lng", "rating", "open_hours",
        "is_open", "price_band"
    ]

    dish_fields = [
        "id", "restaurant_id", "name", "veg_type",
        "jain_friendly", "spice_level", "allergens",
        "price", "prep_minutes", "rating"
    ]

    restaurant_fields_ok = check_required_fields(
        restaurants, restaurant_fields, "Restaurants"
    )

    dish_fields_ok = check_required_fields(
        dishes, dish_fields, "Dishes"
    )

    # 3. Check dish-to-restaurant relationships
    print("\n3. RELATIONSHIP VALIDATION")

    restaurant_ids = {r["id"] for r in restaurants}

    invalid_references = [
        dish["id"]
        for dish in dishes
        if dish["restaurant_id"] not in restaurant_ids
    ]

    print("Dishes with invalid restaurant references:",
          len(invalid_references))

    if invalid_references:
        print("  Examples:", invalid_references[:10])

    # 4. Dataset distribution
    print("\n4. DATA DISTRIBUTION")

    print("Cities:")
    print(Counter(r["city"] for r in restaurants))

    print("\nCuisines:")
    print(Counter(r["cuisine"] for r in restaurants))

    print("\nDietary types:")
    print(Counter(d["veg_type"] for d in dishes))

    print("\nSpice levels:")
    print(Counter(d["spice_level"] for d in dishes))

    print("\nAllergens:")
    allergen_counts = Counter(
        allergen
        for dish in dishes
        for allergen in dish["allergens"]
    )
    print(allergen_counts)

    # 5. Basic numeric checks
    print("\n5. NUMERIC VALIDATION")

    invalid_prices = [
        d["id"] for d in dishes
        if not isinstance(d["price"], (int, float))
        or d["price"] <= 0
    ]

    invalid_spice = [
        d["id"] for d in dishes
        if not isinstance(d["spice_level"], int)
        or not 1 <= d["spice_level"] <= 5
    ]

    invalid_ratings = [
        d["id"] for d in dishes
        if not isinstance(d["rating"], (int, float))
        or not 0 <= d["rating"] <= 5
    ]

    invalid_prep = [
        d["id"] for d in dishes
        if not isinstance(d["prep_minutes"], int)
        or d["prep_minutes"] <= 0
    ]

    print("Invalid prices:", len(invalid_prices))
    print("Invalid spice levels:", len(invalid_spice))
    print("Invalid dish ratings:", len(invalid_ratings))
    print("Invalid preparation times:", len(invalid_prep))

    # 6. Intent overview
    print("\n6. SAMPLE INTENTS")

    print("Total intents:", len(intents))

    print("Dietary profiles:")
    print(Counter(
        intent["profile"]["diet"]
        for intent in intents
    ))

    # 7. Final summary
    checks = {
        "Restaurant IDs": restaurant_ids_ok,
        "Dish IDs": dish_ids_ok,
        "Intent IDs": intent_ids_ok,
        "Restaurant fields": restaurant_fields_ok,
        "Dish fields": dish_fields_ok,
        "Restaurant references": len(invalid_references) == 0,
        "Dish prices": len(invalid_prices) == 0,
        "Spice levels": len(invalid_spice) == 0,
        "Dish ratings": len(invalid_ratings) == 0,
        "Preparation times": len(invalid_prep) == 0,
    }

    print("\n" + "=" * 60)
    print("FINAL VALIDATION SUMMARY")
    print("=" * 60)

    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'CHECK'} - {name}")

    print(
        f"\nPassed: {sum(checks.values())}/{len(checks)} checks"
    )


if __name__ == "__main__":
    main()
