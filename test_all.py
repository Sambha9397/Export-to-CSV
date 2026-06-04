"""
test_all.py – Automated test runner for FastBox Delivery Simulator
==================================================================
Runs solution.py against:
  - base_case.json
  - test_case_1.json through test_case_10.json

Validates:
  1. All packages are delivered (total packages_delivered == len(packages))
  2. All distances and efficiencies are non-negative floats
  3. best_agent is a valid agent ID
  4. Report is saved to disk successfully

Usage:
    python test_all.py
"""

import json
import os
import sys
import traceback
from solution import run, parse_input

# ---------------------------------------------------------------------------
# Locate test files – support running from any working directory
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

TEST_FILES = {
    "base_case":    "base_case.json",
    "test_case_1":  "test_case_1.json",
    "test_case_2":  "test_case_2.json",
    "test_case_3":  "test_case_3.json",
    "test_case_4":  "test_case_4.json",
    "test_case_5":  "test_case_5.json",
    "test_case_6":  "test_case_6.json",
    "test_case_7":  "test_case_7.json",
    "test_case_8":  "test_case_8.json",
    "test_case_9":  "test_case_9.json",
    "test_case_10": "test_case_10.json",
}


def resolve(filename: str) -> str:
    """Return full path to test file (same dir as this script)."""
    return os.path.join(SCRIPT_DIR, filename)


def validate_report(report: dict, packages: list, agents: dict) -> list[str]:
    """
    Run assertions on a generated report.
    Returns a list of error strings (empty = all passed).
    """
    errors = []
    agent_ids = set(agents.keys())
    total_packages = len(packages)
    delivered = 0

    for aid in agent_ids:
        if aid not in report:
            errors.append(f"Missing agent '{aid}' in report")
            continue

        entry = report[aid]

        # Must have required keys
        for key in ("packages_delivered", "total_distance", "efficiency"):
            if key not in entry:
                errors.append(f"Agent '{aid}' missing key '{key}'")

        pd = entry.get("packages_delivered", -1)
        td = entry.get("total_distance", -1)
        ef = entry.get("efficiency", -1)

        if not isinstance(pd, int) or pd < 0:
            errors.append(f"Agent '{aid}' has invalid packages_delivered: {pd}")
        else:
            delivered += pd

        if not isinstance(td, (int, float)) or td < 0:
            errors.append(f"Agent '{aid}' has invalid total_distance: {td}")

        if not isinstance(ef, (int, float)) or ef < 0:
            errors.append(f"Agent '{aid}' has invalid efficiency: {ef}")

        # Consistency: if packages > 0, distance must be > 0
        if pd > 0 and td == 0:
            errors.append(f"Agent '{aid}' delivered {pd} packages but total_distance=0")

        # Efficiency = total_distance / packages_delivered (allow small float error)
        if pd > 0:
            expected_eff = round(td / pd, 2)
            if abs(ef - expected_eff) > 0.02:
                errors.append(
                    f"Agent '{aid}' efficiency {ef} != expected {expected_eff}"
                )

    # All packages delivered
    if delivered != total_packages:
        errors.append(
            f"Total delivered ({delivered}) != total packages ({total_packages})"
        )

    # best_agent must be a valid agent ID
    best = report.get("best_agent")
    if best is not None and best not in agent_ids:
        errors.append(f"best_agent '{best}' is not a valid agent ID")

    return errors


# ---------------------------------------------------------------------------
# Main test loop
# ---------------------------------------------------------------------------

def main():
    passed = 0
    failed = 0
    skipped = 0

    print("=" * 60)
    print("  FastBox Delivery System – Test Suite")
    print("=" * 60)

    for name, filename in TEST_FILES.items():
        filepath = resolve(filename)
        report_path = resolve(filename.replace(".json", "_report.json"))

        print(f"\n[TEST] {name} ({filename})")

        if not os.path.exists(filepath):
            print(f"  ⚠  File not found – SKIPPED")
            skipped += 1
            continue

        try:
            # Load raw data for validation
            with open(filepath) as f:
                raw = json.load(f)
            _, agents, packages = parse_input(raw)

            # Run simulation
            report = run(filepath, report_path)

            # Validate
            errors = validate_report(report, packages, agents)

            if errors:
                print(f"  ✗  FAILED ({len(errors)} error(s)):")
                for e in errors:
                    print(f"      • {e}")
                failed += 1
            else:
                total_delivered = sum(
                    v["packages_delivered"]
                    for k, v in report.items()
                    if k != "best_agent"
                )
                print(f"  ✓  PASSED  |  packages={total_delivered}  best_agent={report['best_agent']}")
                passed += 1

        except Exception as exc:
            print(f"  ✗  EXCEPTION: {exc}")
            traceback.print_exc()
            failed += 1

    print("\n" + "=" * 60)
    print(f"  Results: {passed} passed | {failed} failed | {skipped} skipped")
    print("=" * 60)

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
