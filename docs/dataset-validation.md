# Dataset Validation Report

## Dataset

Twiggy Genie v1

## Files inspected

- restaurants.json
- dishes.json
- intents.json
- restaurants.csv
- dishes.csv

## Initial validation results

| Check                              | Result |
| ---------------------------------- | -----: |
| Restaurants                        |    120 |
| Unique restaurant IDs              |    120 |
| Dishes                             |  3,000 |
| Unique dish IDs                    |  3,000 |
| Sample intents                     |     40 |
| Unique intent IDs                  |     40 |
| Missing required restaurant fields |      0 |
| Missing required dish fields       |      0 |
| Invalid restaurant references      |      0 |
| Invalid prices                     |      0 |
| Invalid dish ratings               |      0 |
| Invalid preparation times          |      0 |

## Known data-quality issue

The dataset README specifies spice_level values from 1 to 5.

However, initial JSON validation found 430 dishes with spice_level = 0.

These records are preserved without modification.

The value 0 is treated as an out-of-spec value until its intended meaning is established. It must not automatically be interpreted as a verified no-spice classification.

## Data handling policy

- Preserve original restaurant and dish IDs.
- Preserve source records.
- Do not silently modify invalid values.
- Validate foreign-key relationships before database ingestion.
- Keep data-quality findings documented.
