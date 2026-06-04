# FastBox Mystery Delivery System

A Python logistics simulator for the FastBox delivery company.

## Files

| File | Description |
|------|-------------|
| `solution.py` | Core simulator – parse, assign, simulate, report |
| `test_all.py` | Automated test runner for all 11 test cases |
| `data.json` | Your input file (rename/symlink any test case here) |
| `report.json` | Generated output report |

## Setup

No external dependencies – uses Python standard library only (json, math, sys, os).

Requires **Python 3.10+** (uses `list[str]` type hint syntax).

## Usage

### Run on a single file

```bash
python solution.py data.json
# Output → data_report.json

python solution.py base_case.json report.json
# Output → report.json (custom path)
```

### Run all tests

```bash
python test_all.py
```

Expected output: `11 passed | 0 failed | 0 skipped`

## Input Format

Two formats are supported automatically:

**List style** (base_case.json):
```json
{
  "warehouses": [{"id": "W1", "location": [0, 0]}],
  "agents":     [{"id": "A1", "location": [5, 5]}],
  "packages":   [{"id": "P1", "warehouse_id": "W1", "destination": [30, 40]}]
}
```

**Dict style** (test_case_*.json):
```json
{
  "warehouses": {"W1": [0, 0]},
  "agents":     {"A1": [5, 5]},
  "packages":   [{"id": "P1", "warehouse": "W1", "destination": [30, 40]}]
}
```

## Output Format

```json
{
  "A1": {"packages_delivered": 2, "total_distance": 85.32, "efficiency": 42.66},
  "A2": {"packages_delivered": 2, "total_distance": 120.12, "efficiency": 60.06},
  "A3": {"packages_delivered": 1, "total_distance": 50.00, "efficiency": 50.00},
  "best_agent": "A1"
}
```

## Design Assumptions

All ambiguous scenarios are resolved as documented in `solution.py` header. Summary:

1. **Input format flexibility** – both list-style and dict-style JSON are parsed automatically.

2. **Assignment strategy** – each package is assigned (upfront, not greedily) to the nearest
   agent based on Euclidean distance from the *agent's starting position* to the package's
   warehouse. Tie-break: lexicographically smallest agent ID.

3. **Delivery route** – per assigned package: `current_position → warehouse → destination`.
   After each delivery, the agent's position updates to the destination.

4. **Efficiency** – `total_distance / packages_delivered`. Zero if no packages delivered.

5. **Best agent** – lowest efficiency score (fewest avg km per delivery). Tie-break:
   lexicographically smallest ID. Only agents with ≥1 delivery are considered.

6. **Rounding** – distances and efficiency rounded to 2 decimal places.
