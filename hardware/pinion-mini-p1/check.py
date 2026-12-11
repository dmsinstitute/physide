"""Reproduce the paper budget and compatibility checks for Pinion Mini P1."""

import json
from decimal import Decimal
from pathlib import Path

parts = json.loads(Path(__file__).with_name("parts.json").read_text(), parse_float=Decimal)
electrical = parts["electrical"]
aircraft_cost = sum(line["price_usd"] for line in parts["parts"])
ground_cost = sum(line["price_allowance_usd"] for line in parts["ground_equipment"])
mass = sum(line["airborne_mass_allowance_g"] for line in parts["parts"])
full_v = electrical["full_cell_v"] * electrical["pack_series_cells"]
screened_v = electrical["maximum_screened_cell_v"] * electrical["pack_series_cells"]
supply_w = electrical["regulator_output_v"] * electrical["regulator_catalog_typical_max_a"]
bench_load_w = (electrical["regulator_output_v"] - electrical["bench_output_tolerance_v"]) * electrical["bench_load_a"]
assert aircraft_cost <= parts["aircraft_budget_cap_usd"]
assert mass <= parts["mass_budget"]["design_target_g"] < parts["mass_budget"]["hard_limit_exclusive_g"]
assert electrical["regulator_catalog_input_min_v"] < electrical["minimum_planned_bus_v"] < full_v
assert full_v <= screened_v < electrical["regulator_catalog_input_max_v"]
assert supply_w > bench_load_w >= electrical["air_unit_required_supply_w"]

result = {
    "revision": parts["revision"],
    "aircraft_parts_usd": str(aircraft_cost),
    "parts_cap_usd": parts["aircraft_budget_cap_usd"],
    "ground_equipment_allowance_usd": str(ground_cost),
    "aircraft_and_ground_equipment_usd": str(aircraft_cost + ground_cost),
    "airborne_mass_allocation_g": mass,
    "selection_margin_to_240_g": parts["mass_budget"]["design_target_g"] - mass,
    "maximum_planned_full_pack_v": str(full_v),
    "maximum_screened_pack_v": str(screened_v),
    "catalog_typical_regulator_w": str(supply_w),
    "minimum_bench_load_w": str(bench_load_w),
    "required_regulator_w": electrical["air_unit_required_supply_w"],
    "bench_fit_and_power_checks_passed": None,
    "flight_and_recording_checks_passed": None,
    "physical_validation": False
}
print(json.dumps(result, indent=2))
