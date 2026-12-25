"""Read-only consistency audit for the active research plan and frozen evidence."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote


REPO_ROOT = Path(__file__).resolve().parents[1]


def audit() -> dict[str, object]:
    from build_research_dashboard_data import read_tasks

    sys.path.insert(0, str(REPO_ROOT / "src"))
    from glof_pipeline.benchmark_causal_pairs import summarize_sensitivity_gates

    tasks = read_tasks()  # Also validates tracker/map status and milestone agreement.
    mapping = json.loads(
        (REPO_ROOT / "refine-logs/MAINLINE_RUN_MAP.json").read_text(encoding="utf-8")
    )
    legacy_ids = [
        legacy for row in mapping["runs"] for legacy in row["legacy_runs"]
    ] + mapping["supporting_legacy_runs"] + mapping["paused_legacy_runs"]
    expected_legacy = {f"R{n:03d}" for n in range(1, 38)}
    if len(legacy_ids) != len(set(legacy_ids)) or set(legacy_ids) != expected_legacy:
        raise ValueError("Legacy Run coverage is incomplete or duplicated")
    for row in mapping["runs"]:
        if row["status"] == "DONE" and not row["evidence_paths"]:
            raise ValueError(f"Completed run lacks evidence: {row['run_id']}")
        for path in row["evidence_paths"]:
            if not (REPO_ROOT / path).exists():
                raise ValueError(f"Missing evidence: {path}")

    matrix = json.loads((REPO_ROOT / "artifacts/benchmark/task_dependency_matrix_v0.1.json").read_text(encoding="utf-8"))
    if not matrix["next_run"].startswith(mapping["next_run"] + "_"):
        raise ValueError("Task matrix next Run disagrees with mainline map")
    if matrix["g2_final_pass"] is not None:
        raise ValueError("G2 has not been run")

    sensitivity_path = REPO_ROOT / "artifacts/benchmark/causal_pair_sensitivity_v0.1.json"
    result = json.loads(sensitivity_path.read_text(encoding="utf-8"))
    expected = summarize_sensitivity_gates(
        result["pairs"], baseline_smoke_gate_pass=result["baseline_smoke_gate_pass"]
    )
    for key, value in expected.items():
        if result.get(key) != value:
            raise ValueError(f"Sensitivity interpretation drift: {key}")
    original = json.loads((REPO_ROOT / "archive/legacy_scope/pre_audit_20261209/causal_pair_sensitivity_v0.1.json").read_text(encoding="utf-8"))
    for key in ("pairs", "scenarios", "configurations"):
        if result[key] != original[key]:
            raise ValueError(f"Audit must not alter frozen measurements: {key}")

    active_docs = [
        "README.md", "HANDOFF.md", "CURRENT_WORK_SUMMARY.md",
        "PROJECT_ROADMAP.md", "PROJECT_OVERVIEW.md", "RESEARCH_ROUTE_CURRENT.md",
        "PAPER_INTRODUCTION.md",
        "artifacts/benchmark/R012_local_chain_task_contract_v0.1.md",
        "BENCHMARK_ENGINEERING_FRAMEWORK.md", "WORKSPACE.md",
        "refine-logs/EXPERIMENT_PLAN.md", "refine-logs/EXPERIMENT_TRACKER.md",
        "archive/legacy_scope/LEGACY_ASSET_INDEX.md",
        "artifacts/benchmark/RESEARCH_AUDIT_20261209.md",
    ]
    current = [r["run_id"] for r in mapping["runs"] if r["status"] == "IN_PROGRESS"]
    if current != [mapping["next_run"]] or not matrix["next_run"].startswith(current[0]+"_"):
        raise ValueError("Active run mismatch")
    public = json.loads((REPO_ROOT / "artifacts/benchmark/unified_v01/status.json").read_text(encoding="utf8"))
    if public["active_run"] != current[0] or public["active_run"] not in (REPO_ROOT/"README.md").read_text(encoding="utf8"):
        raise ValueError("Public status mismatch")
    if public["formal_test_frozen"] or public["independent_audit"] != "unavailable":
        raise ValueError("Pilot status requires an explicit revision and new evidence")
    from verify_u01 import verify
    verified_files = verify()
    checked_links = 0
    for path in active_docs:
        doc = REPO_ROOT / path
        body = doc.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
            target = unquote(target.strip("<>").split("#")[0])
            if not target or re.match(r"^[a-zA-Z]+:", target):
                continue
            if not (doc.parent / target).exists():
                raise ValueError(f"Broken active-document link: {path} -> {target}")
            checked_links += 1
    return {
        "status": "pass",
        "formal_test_frozen": public["formal_test_frozen"],
        "independent_audit": public["independent_audit"],
        "evidence_level": public["evidence_level"],
        "u01_development_files_checked": verified_files,
        "frozen_scope": "legacy sensitivity pairs, scenarios and configurations only",
        "audit_scope": "planning_links_and_frozen_summary_consistency_only",
        "not_checked": [
            "all_configuration_trajectory_quality",
            "physical_validation",
            "task_identifiability",
            "multimodal_complementarity",
            "paper_novelty",
        ],
        "run_namespace": mapping["namespace"],
        "mainline_runs": len(tasks), "legacy_runs_accounted_for": len(legacy_ids),
        "active_documents": len(active_docs), "local_links_checked": checked_links,
        "frozen_measurements_unchanged": True, "g1_final_pass": result["g1_final_pass"],
        "categorical_pilot_pass": result["categorical_pilot_pass"],
        "g2_final_pass": result["g2_final_pass"], "next_run": mapping["next_run"],
    }


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
