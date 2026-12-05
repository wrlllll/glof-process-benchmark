from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = (
    "evidence_id",
    "stage",
    "target_variables",
    "source_title",
    "source_year",
    "source_type",
    "evidence_grade",
    "truth_role",
    "independence",
    "current_model_relation",
    "comparison_role",
    "candidate_metrics",
    "applicability_gap",
    "claim_ceiling",
    "access_status",
    "validation_status",
    "source_uri",
)

VALID_STAGES = {"P0", "P1", "P2", "P3", "P4", "P0-P4"}
VALID_GRADES = {"A1", "A2", "B", "C", "D", "X"}
VALID_TRUTH_ROLES = {
    "direct_field_measurement",
    "post_event_reconstruction",
    "physical_experiment",
    "model_output",
    "synthetic_assumption",
    "evidence_gap",
}
VALID_INDEPENDENCE = {
    "independent",
    "partially_independent",
    "not_independent",
    "not_applicable",
}


def load_validation_evidence(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing_columns = [field for field in REQUIRED_FIELDS if field not in (reader.fieldnames or [])]
        if missing_columns:
            raise ValueError(f"Missing validation-evidence columns: {missing_columns}")
        return [{key: (value or "").strip() for key, value in row.items()} for row in reader]


def audit_validation_evidence(
    records: list[dict[str, str]],
    *,
    source_sha256: str | None = None,
) -> dict[str, Any]:
    ids = [record["evidence_id"] for record in records]
    strict_external_by_stage = {
        stage: any(
            record["stage"] == stage
            and record["independence"] == "independent"
            and record["evidence_grade"] in {"A1", "A2", "B"}
            and record["truth_role"]
            in {
                "direct_field_measurement",
                "post_event_reconstruction",
                "physical_experiment",
            }
            for record in records
        )
        for stage in ("P1", "P2", "P3", "P4")
    }

    checks = {
        "records_present": bool(records),
        "required_fields_nonempty": all(
            all(record.get(field, "") for field in REQUIRED_FIELDS) for record in records
        ),
        "evidence_ids_unique": len(ids) == len(set(ids)),
        "stage_values_valid": all(record["stage"] in VALID_STAGES for record in records),
        "grade_values_valid": all(
            record["evidence_grade"] in VALID_GRADES for record in records
        ),
        "truth_roles_valid": all(
            record["truth_role"] in VALID_TRUTH_ROLES for record in records
        ),
        "independence_values_valid": all(
            record["independence"] in VALID_INDEPENDENCE for record in records
        ),
        "model_outputs_not_labeled_as_field_truth": all(
            record["evidence_grade"] != "C"
            or record["truth_role"] == "model_output"
            for record in records
        ),
        "synthetic_inputs_not_labeled_as_validation_truth": all(
            record["evidence_grade"] != "D"
            or record["truth_role"] == "synthetic_assumption"
            for record in records
        ),
        "gaps_explicitly_labeled": all(
            record["evidence_grade"] != "X"
            or record["truth_role"] == "evidence_gap"
            for record in records
        ),
        "formula_sources_not_claimed_independent": all(
            record["current_model_relation"] != "formula_source"
            or record["independence"] != "independent"
            for record in records
        ),
        "strict_external_candidate_identified_for_each_physical_stage": all(
            strict_external_by_stage.values()
        ),
        "end_to_end_truth_gap_explicit": any(
            record["stage"] == "P0-P4"
            and record["evidence_grade"] == "X"
            and record["truth_role"] == "evidence_gap"
            for record in records
        ),
        "tsho_reference_kept_as_model_output": all(
            "TSHO_GLOF_SIM" not in record["evidence_id"]
            or (
                record["evidence_grade"] == "C"
                and record["truth_role"] == "model_output"
            )
            for record in records
        ),
    }

    return {
        "schema_version": "0.1",
        "matrix_semantics": "stagewise_validation_evidence_not_end_to_end_field_truth",
        "record_count": len(records),
        "source_sha256": source_sha256,
        "stage_counts": dict(sorted(Counter(record["stage"] for record in records).items())),
        "grade_counts": dict(
            sorted(Counter(record["evidence_grade"] for record in records).items())
        ),
        "truth_role_counts": dict(
            sorted(Counter(record["truth_role"] for record in records).items())
        ),
        "strict_external_candidate_by_stage": strict_external_by_stage,
        "current_conclusion": {
            "software_verification": "available",
            "metamorphic_direction_checks": "available",
            "component_physical_validation": "candidate_evidence_identified_not_yet_evaluated",
            "end_to_end_field_validation": "not_available",
            "reference_model_outputs_are_truth": False,
        },
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
    }


def export_quality_report(matrix_path: Path, output_path: Path) -> dict[str, Any]:
    source_bytes = matrix_path.read_bytes()
    records = load_validation_evidence(matrix_path)
    report = audit_validation_evidence(
        records,
        source_sha256=hashlib.sha256(source_bytes).hexdigest(),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report
