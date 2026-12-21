
import csv
import json
from pathlib import Path
from collections import Counter

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "twiggy_genie_v1"


def load_json(filename):
    path = DATA_DIR / filename

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def inspect_json(filename):
    print(f"\n{'=' * 60}")
    print(f"JSON FILE: {filename}")
    print("=" * 60)

    data = load_json(filename)

    print("Top-level type:", type(data).__name__)

    if isinstance(data, list):
        records = data
    elif isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))

        # Identify a possible list of records
        records = next(
            (value for value in data.values() if isinstance(value, list)),
            None
        )

        if records is None:
            records = [data]
    else:
        records = []

    print("Record count:", len(records))

    if records and isinstance(records[0], dict):
        print("Fields:", list(records[0].keys()))
        print("\nFirst record:")
        print(json.dumps(records[0], indent=2, ensure_ascii=False))

        # Check for duplicate IDs
        id_fields = ["id", "restaurant_id", "dish_id"]

        for field in id_fields:
            if all(field in record for record in records):
                values = [record[field] for record in records]
                duplicates = [
                    value for value, count in Counter(values).items()
                    if count > 1
                ]

                print(f"\n{field} duplicates:", duplicates[:10])
                break


def inspect_csv(filename):
    print(f"\n{'=' * 60}")
    print(f"CSV FILE: {filename}")
    print("=" * 60)

    path = DATA_DIR / filename

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    print("Record count:", len(rows))
    print("Columns:", reader.fieldnames)

    if rows:
        print("\nFirst record:")
        print(json.dumps(rows[0], indent=2, ensure_ascii=False))


def main():
    if not DATA_DIR.exists():
        print("Dataset directory not found:", DATA_DIR)
        return

    print("TWIGGY GENIE DATASET INSPECTION")
    print("Dataset directory:", DATA_DIR)

    inspect_json("restaurants.json")
    inspect_json("dishes.json")
    inspect_json("intents.json")

    inspect_csv("restaurants.csv")
    inspect_csv("dishes.csv")

    print("\n\nDATASET INSPECTION COMPLETED")


if __name__ == "__main__":
    main()
