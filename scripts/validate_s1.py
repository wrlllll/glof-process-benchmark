from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

try:
    import jsonschema
    import yaml
except ImportError as exc:
    raise SystemExit(f"缺少校验依赖: {exc.name}. 请安装 jsonschema 和 PyYAML。")


ROOT = Path(__file__).resolve().parents[1]
S1 = ROOT / "artifacts" / "s1"
SCHEMA_PATH = S1 / "scenario_schema_v0.1.json"
VARIABLES_PATH = S1 / "process_variables_v0.1.csv"
STATES_PATH = S1 / "process_states_v0.1.yaml"
REGISTRY_PATH = S1 / "model_registry_v0.1.yaml"
VALID_PATH = S1 / "examples" / "scenario_valid_minimal.json"
INVALID_CASES_PATH = S1 / "examples" / "invalid" / "invalid_cases.json"

STAGE_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def apply_operation(document: dict, operation: dict) -> None:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in operation["path"].strip("/").split("/")]
    parent = document
    for part in parts[:-1]:
        parent = parent[int(part)] if isinstance(parent, list) else parent[part]
    key = parts[-1]
    if operation["op"] == "remove":
        if isinstance(parent, list):
            parent.pop(int(key))
        else:
            parent.pop(key)
    elif operation["op"] == "replace":
        if isinstance(parent, list):
            parent[int(key)] = operation["value"]
        else:
            parent[key] = operation["value"]
    else:
        raise ValueError(f"不支持的操作: {operation['op']}")


def schema_errors(scenario: dict, schema: dict) -> list[str]:
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    return [error.message for error in validator.iter_errors(scenario)]


def semantic_error_codes(scenario: dict) -> list[str]:
    codes: list[str] = []
    environment = scenario.get("environment", {})
    lake = environment.get("lake", {})
    dam = environment.get("dam", {})
    if all(k in lake for k in ["surface_elevation_m"]) and all(k in dam for k in ["crest_elevation_m", "freeboard_m"]):
        expected = dam["crest_elevation_m"] - lake["surface_elevation_m"]
        if abs(expected - dam["freeboard_m"]) > 0.1:
            codes.append("E_FREEBOARD")

    modules = scenario.get("workflow", {}).get("modules", [])
    module_stages = {module.get("stage") for module in modules}
    if module_stages != set(STAGE_ORDER):
        codes.append("E_MODULES")

    results = scenario.get("process_results", [])
    result_stages = [item.get("stage") for item in results if item.get("stage") in STAGE_ORDER]
    if result_stages != sorted(result_stages, key=STAGE_ORDER.get) or len(result_stages) != len(set(result_stages)):
        codes.append("E_STAGE_ORDER")

    outputs_by_stage = {item.get("stage"): item.get("outputs", {}) for item in results}
    overtopping = outputs_by_stage.get("P3", {}).get("overtopping_state")
    erosion = outputs_by_stage.get("P4", {}).get("erosion_state")
    breach_formed = outputs_by_stage.get("P4", {}).get("breach_formed")
    if overtopping == "no_overtopping" and erosion not in {None, "none", "not_evaluated"}:
        codes.append("E_STATE")
    if erosion == "breach_formed" and breach_formed is not True:
        codes.append("E_BREACH_CONSISTENCY")
    if breach_formed is False and any(key in outputs_by_stage.get("P4", {}) for key in ["breach_width_m", "breach_depth_m"]):
        codes.append("E_BREACH_GEOMETRY")
    return codes


def validate_supporting_specs() -> None:
    with VARIABLES_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    required_columns = {
        "variable_id", "stage", "name_zh", "data_type", "unit", "role",
        "source_type", "required", "valid_range", "uncertainty"
    }
    if not rows or not required_columns.issubset(rows[0]):
        raise AssertionError("变量字典为空或缺少必要列")
    variable_ids = [row["variable_id"] for row in rows]
    if len(variable_ids) != len(set(variable_ids)):
        raise AssertionError("变量字典存在重复 variable_id")
    if {row["stage"] for row in rows} != set(STAGE_ORDER):
        raise AssertionError("变量字典未覆盖 P0-P4")

    states = yaml.safe_load(STATES_PATH.read_text(encoding="utf-8"))
    if [item["id"] for item in states["process_scope"]["stages"]] != list(STAGE_ORDER):
        raise AssertionError("状态规范的阶段顺序错误")
    constraint_ids = [item["id"] for item in states["constraints"]]
    if len(constraint_ids) != len(set(constraint_ids)):
        raise AssertionError("状态规范存在重复 constraint id")

    registry = yaml.safe_load(REGISTRY_PATH.read_text(encoding="utf-8"))
    model_ids = [item["model_id"] for item in registry["models"]]
    if len(model_ids) != len(set(model_ids)):
        raise AssertionError("模型注册表存在重复 model_id")
    print(f"PASS supporting specs: {len(rows)} variables, {len(constraint_ids)} constraints, {len(model_ids)} models")


def main() -> int:
    schema = load_json(SCHEMA_PATH)
    valid_scenario = load_json(VALID_PATH)
    invalid_cases = load_json(INVALID_CASES_PATH)

    validate_supporting_specs()

    valid_schema_errors = schema_errors(valid_scenario, schema)
    valid_semantic_errors = semantic_error_codes(valid_scenario)
    if valid_schema_errors or valid_semantic_errors:
        print("FAIL valid scenario")
        for error in valid_schema_errors:
            print(f"  E_SCHEMA: {error}")
        for code in valid_semantic_errors:
            print(f"  {code}")
        return 1
    print("PASS valid scenario: schema and semantic constraints")

    failures = 0
    for case in invalid_cases:
        scenario = copy.deepcopy(valid_scenario)
        for operation in case["operations"]:
            apply_operation(scenario, operation)
        detected = set(semantic_error_codes(scenario))
        if schema_errors(scenario, schema):
            detected.add("E_SCHEMA")
        expected = case["expected_error"]
        if expected in detected:
            print(f"PASS {case['case_id']}: rejected with {expected}")
        else:
            failures += 1
            print(f"FAIL {case['case_id']}: expected {expected}, detected {sorted(detected)}")

    if failures:
        print(f"S1 validation failed: {failures} invalid cases were not correctly rejected")
        return 1
    print(f"PASS invalid scenarios: {len(invalid_cases)} of {len(invalid_cases)} correctly rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
