"""
FastBox Mystery Delivery System Simulator
==========================================
Simulates one day of delivery operations:
  - Reads warehouse, agent, and package data from JSON
  - Assigns each package to the nearest agent (by Euclidean distance: agent → warehouse)
  - Simulates pickup + delivery, accumulating total distance per agent
  - Produces a report with packages delivered, total distance, efficiency, and best agent
  - Saves report to report.json

BONUS FEATURE – Export Top Performer to CSV:
  - After simulation, the best (most efficient) agent's full stats are exported to a CSV.
  - CSV columns: run_timestamp, source_file, agent_id, packages_delivered,
    total_distance, efficiency, rank.
  - CSV path is auto-derived from the input filename (e.g. data_top_performer.csv),
    or pass --csv <path> on the command line.
  - ASSUMPTION: "Top performer" = best_agent in the report (lowest efficiency score).
  - ASSUMPTION: If the CSV already exists, the new row is APPENDED so you can
    accumulate results across many runs into one master file for trend analysis.
  - ASSUMPTION: If no agent delivered any packages, only the header is written.

ASSUMPTIONS (documented per assignment instructions):
----------------------------------------------------
1. INPUT FORMAT FLEXIBILITY:
   - Base case uses list-style warehouses/agents (with 'id'+'location' keys) and
     'warehouse_id' in packages.
   - Test cases 1-10 use dict-style warehouses/agents and 'warehouse' in packages.
   - Both formats are handled automatically.

2. AGENT-PACKAGE ASSIGNMENT:
   - Distance is measured from the agent's starting position to the package's warehouse.
   - All packages are assigned upfront (not greedily). Agent positions do not update
     between assignments.
   - TIE-BREAKING: equidistant agents resolved by lexicographically smaller ID.

3. DELIVERY SIMULATION (distance calculation):
   - For each agent, packages are delivered in the order they were assigned.
   - Route per package: current_position -> warehouse -> destination.
   - Agent position updates to the destination after each delivery.
   - Total distance = sum of all segment distances.

4. EFFICIENCY:
   - Defined as total_distance / packages_delivered (avg distance per delivery).
   - If an agent delivers 0 packages, efficiency is 0.0 (avoids division by zero).

5. BEST AGENT:
   - The agent with the lowest efficiency score among those with >= 1 delivery.
   - TIE-BREAKING: lexicographically smallest agent ID.
   - If no packages were delivered at all, best_agent is null.

6. ROUNDING: Distances and efficiency rounded to 2 decimal places.
"""

import json
import math
import sys
import os
import csv
from datetime import datetime
from copy import deepcopy


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def euclidean(p1: list, p2: list) -> float:
    """Return Euclidean distance between two [x, y] points."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


# ---------------------------------------------------------------------------
# Input parsing – handles both list-style and dict-style JSON
# ---------------------------------------------------------------------------

def parse_input(data: dict) -> tuple[dict, dict, list]:
    """
    Parse input JSON into:
      warehouses : {id -> [x, y]}
      agents     : {id -> [x, y]}
      packages   : list of {'id', 'warehouse', 'destination'}

    Supports two formats:
      - List style  (base_case): warehouses/agents as lists of {id, location}
      - Dict style  (test cases): warehouses/agents as dicts of id -> [x, y]
    """
    raw_warehouses = data["warehouses"]
    raw_agents = data["agents"]
    raw_packages = data["packages"]

    # --- Warehouses ---
    if isinstance(raw_warehouses, list):
        warehouses = {w["id"]: w["location"] for w in raw_warehouses}
    else:
        warehouses = {k: list(v) for k, v in raw_warehouses.items()}

    # --- Agents ---
    if isinstance(raw_agents, list):
        agents = {a["id"]: list(a["location"]) for a in raw_agents}
    else:
        agents = {k: list(v) for k, v in raw_agents.items()}

    # --- Packages ---
    packages = []
    for p in raw_packages:
        warehouse_key = p.get("warehouse") or p.get("warehouse_id")
        packages.append({
            "id": p["id"],
            "warehouse": warehouse_key,
            "destination": list(p["destination"])
        })

    return warehouses, agents, packages


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def assign_packages(warehouses: dict, agents: dict, packages: list) -> dict:
    """
    Assign each package to the nearest agent.

    For each package, compute the distance from every agent to the package's
    warehouse and pick the closest one (tie-break: lexicographically smaller ID).

    Returns: {agent_id -> [list of package dicts]}
    """
    assignments = {aid: [] for aid in agents}

    for pkg in packages:
        warehouse_loc = warehouses[pkg["warehouse"]]

        # Find nearest agent (tie-break: smallest ID)
        best_agent = min(
            agents.keys(),
            key=lambda aid: (euclidean(agents[aid], warehouse_loc), aid)
        )
        assignments[best_agent].append(pkg)

    return assignments


def simulate(agents: dict, assignments: dict, warehouses: dict) -> dict:
    """
    Simulate deliveries for each agent.

    Route: current_position -> warehouse -> destination (repeated per package).
    Agent position updates after each delivery.

    Returns: {agent_id -> {'packages_delivered': int, 'total_distance': float}}
    """
    results = {}
    # Use deep copy so we don't mutate the original agent positions
    positions = deepcopy(agents)

    for aid, pkgs in assignments.items():
        total_dist = 0.0
        current_pos = positions[aid]

        for pkg in pkgs:
            warehouse_loc = warehouses[pkg["warehouse"]]
            destination = pkg["destination"]

            # Agent travels to warehouse, then to destination
            total_dist += euclidean(current_pos, warehouse_loc)
            total_dist += euclidean(warehouse_loc, destination)

            # Update current position to destination
            current_pos = destination

        results[aid] = {
            "packages_delivered": len(pkgs),
            "total_distance": round(total_dist, 2)
        }

    return results


def generate_report(simulation_results: dict) -> dict:
    """
    Build the final report dict with efficiency scores and best_agent.
    Efficiency = total_distance / packages_delivered (avg distance per delivery).
    Best agent = lowest efficiency among agents with >= 1 delivery (tie: smallest ID).
    """
    report = {}

    for aid, res in simulation_results.items():
        delivered = res["packages_delivered"]
        total_dist = res["total_distance"]
        efficiency = round(total_dist / delivered, 2) if delivered > 0 else 0.0

        report[aid] = {
            "packages_delivered": delivered,
            "total_distance": total_dist,
            "efficiency": efficiency
        }

    # Best agent: lowest efficiency among those who delivered something
    active_agents = [(aid, v["efficiency"]) for aid, v in report.items()
                     if v["packages_delivered"] > 0]

    if active_agents:
        best_agent = min(active_agents, key=lambda x: (x[1], x[0]))[0]
    else:
        best_agent = None

    report["best_agent"] = best_agent
    return report


# ---------------------------------------------------------------------------
# BONUS: Export top performer to CSV
# ---------------------------------------------------------------------------

def export_top_performer_csv(report: dict, csv_path: str, source_file: str = "") -> None:
    """
    BONUS FEATURE: Export the best (top-performing) agent's stats to a CSV file.

    CSV columns:
      run_timestamp      - ISO datetime when the export was generated
      source_file        - basename of the input JSON file
      agent_id           - ID of the top performer (best_agent)
      packages_delivered - number of packages this agent delivered
      total_distance     - total distance travelled (rounded to 2 dp)
      efficiency         - average distance per delivery (rounded to 2 dp)
      rank               - always 1 (this is the #1 performer)

    If the CSV already exists, the row is APPENDED (no duplicate header).
    If no best_agent exists, only the header row is written.
    """
    best_id = report.get("best_agent")
    file_exists = os.path.isfile(csv_path)

    fieldnames = [
        "run_timestamp",
        "source_file",
        "agent_id",
        "packages_delivered",
        "total_distance",
        "efficiency",
        "rank",
    ]

    with open(csv_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        # Write header only when creating a fresh file
        if not file_exists:
            writer.writeheader()

        if best_id is None:
            print(f"[!] No best agent (0 deliveries) – CSV header written to {csv_path}")
            return

        agent_stats = report[best_id]
        writer.writerow({
            "run_timestamp":      datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_file":        os.path.basename(source_file),
            "agent_id":           best_id,
            "packages_delivered": agent_stats["packages_delivered"],
            "total_distance":     agent_stats["total_distance"],
            "efficiency":         agent_stats["efficiency"],
            "rank":               1,
        })

    action = "appended to" if file_exists else "saved"
    print(f"[✓] Top performer CSV {action} → {csv_path}")


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

def run(input_path: str, output_path: str = None, csv_path: str = None) -> dict:
    """
    Full pipeline: load JSON -> parse -> assign -> simulate -> report -> save.
    Optionally exports top performer to CSV if csv_path is provided.
    Returns the report dict.
    """
    with open(input_path, "r") as f:
        data = json.load(f)

    warehouses, agents, packages = parse_input(data)
    assignments = assign_packages(warehouses, agents, packages)
    sim_results = simulate(agents, assignments, warehouses)
    report = generate_report(sim_results)

    # Save JSON report
    if output_path is None:
        base = os.path.splitext(input_path)[0]
        output_path = base + "_report.json"

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"[✓] Report saved → {output_path}")

    # BONUS: export top performer CSV
    if csv_path is not None:
        export_top_performer_csv(report, csv_path, source_file=input_path)

    return report


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    args = sys.argv[1:]

    if not args:
        print("Usage: python solution.py <input.json> [output.json] [--csv <csv_path>]")
        print("\nExample:")
        print("  python solution.py data.json")
        print("  python solution.py data.json report.json --csv top_performer.csv")
        sys.exit(0)

    # Parse --csv flag
    csv_out = None
    if "--csv" in args:
        idx = args.index("--csv")
        if idx + 1 < len(args):
            csv_out = args[idx + 1]
            args = args[:idx] + args[idx + 2:]
        else:
            print("Error: --csv requires a file path argument")
            sys.exit(1)

    input_file = args[0]
    output_file = args[1] if len(args) >= 2 else None

    # Default CSV path if --csv not given: derive from input filename
    if csv_out is None:
        base = os.path.splitext(input_file)[0]
        csv_out = base + "_top_performer.csv"

    report = run(input_file, output_file, csv_path=csv_out)
    print(json.dumps(report, indent=2))
