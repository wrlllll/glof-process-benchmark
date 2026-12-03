from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

from .serialization import write_json


CROSS_REGION_ID = "GLOF_CROSS_REGION_INTAKE_V0_1"
TSHO_TOPOBATHY_DOI = "10.5285/8e483692-3b65-41d2-a7fd-5a3cd589a71c"
TSHO_SIMULATION_DOI = "10.5285/f4292d99-de93-4a28-a821-b2a6a826df4c"


def candidate_records() -> list[dict[str, Any]]:
    return [
        {
            "candidate_id": "TSHO_ROLPA_NPL",
            "site_name": "Tsho Rolpa",
            "country": "Nepal",
            "region": "Rolwaling Himalaya",
            "evidence": {
                "topobathymetry": 5,
                "reference_model_outputs": 5,
                "license_and_access": 5,
                "observed_event_or_intervention": 2,
                "methodological_independence": 5,
                "p0_p4_process_fit": 4,
            },
            "strengths": [
                "Open 2019 UAV DEM and boat-mounted bathymetry with DOI.",
                "Open 12-scenario 2-D hydrodynamic output dataset with DOI.",
                "Both core datasets use Open Government Licence v3.",
                "Independent Himalayan region and independent reference model family.",
            ],
            "limitations": [
                "No observed historical GLOF outcome for direct event validation.",
                "Trigger and breach scenarios remain hypothetical.",
                "High-resolution raster files are multi-gigabyte downloads.",
            ],
        },
        {
            "candidate_id": "IMJA_TSHO_NPL",
            "site_name": "Imja Tsho",
            "country": "Nepal",
            "region": "Khumbu Himalaya",
            "evidence": {
                "topobathymetry": 4,
                "reference_model_outputs": 5,
                "license_and_access": 4,
                "observed_event_or_intervention": 3,
                "methodological_independence": 2,
                "p0_p4_process_fit": 5,
            },
            "strengths": [
                "Replicable process-chain model and multi-gigabyte supplement on Zenodo.",
                "Documented lake-lowering intervention provides an intervention analogue.",
                "P0-P4 process sequence closely matches the current prototype.",
            ],
            "limitations": [
                "Heller-Hager/BASEMENT process-chain evidence already informs this project.",
                "Using it as the only external case would weaken methodological independence.",
                "No observed GLOF outcome for direct event validation.",
            ],
        },
        {
            "candidate_id": "SOUTH_LHONAK_IND",
            "site_name": "South Lhonak Lake",
            "country": "India",
            "region": "Sikkim Himalaya",
            "evidence": {
                "topobathymetry": 2,
                "reference_model_outputs": 3,
                "license_and_access": 3,
                "observed_event_or_intervention": 5,
                "methodological_independence": 5,
                "p0_p4_process_fit": 5,
            },
            "strengths": [
                "Observed 2023 GLOF with pre/post satellite evidence.",
                "Rock-ice/slope failure, impulse wave, moraine failure, and downstream flood.",
                "Strong event-level external validity potential.",
            ],
            "limitations": [
                "Pre-event bathymetry and topography rely partly on reconstruction.",
                "Key high-resolution imagery has mixed access and licence conditions.",
                "Event attribution and rainfall contribution still require careful separation.",
            ],
        },
    ]


def rank_candidates(
    candidates: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    weights = {
        "topobathymetry": 0.25,
        "reference_model_outputs": 0.20,
        "license_and_access": 0.15,
        "observed_event_or_intervention": 0.15,
        "methodological_independence": 0.15,
        "p0_p4_process_fit": 0.10,
    }
    ranked = []
    for candidate in candidates or candidate_records():
        evidence = candidate["evidence"]
        if set(evidence) != set(weights):
            raise ValueError("Candidate evidence fields do not match frozen weights.")
        if any(not 0 <= float(value) <= 5 for value in evidence.values()):
            raise ValueError("Candidate evidence scores must be between 0 and 5.")
        weighted_score = sum(
            float(evidence[field]) * weight for field, weight in weights.items()
        )
        ranked.append({**candidate, "weighted_score": round(weighted_score, 3)})
    ranked.sort(key=lambda item: (-item["weighted_score"], item["candidate_id"]))
    for index, candidate in enumerate(ranked, start=1):
        candidate["rank"] = index
        candidate["decision"] = "selected" if index == 1 else "deferred"
    return ranked


def tsho_rolpa_source_manifest() -> dict[str, Any]:
    topo_root = (
        "https://catalogue.ceh.ac.uk/datastore/eidchub/"
        f"{TSHO_TOPOBATHY_DOI.split('/')[-1]}"
    )
    simulation_root = (
        "https://catalogue.ceh.ac.uk/datastore/eidchub/"
        f"{TSHO_SIMULATION_DOI.split('/')[-1]}"
    )
    return {
        "manifest_version": "0.1",
        "site_id": "TSHO_ROLPA_NPL_2019",
        "selected_for": "held_out_cross_region_protocol_transfer",
        "sources": [
            {
                "source_id": "ICIMOD_NEPAL_GLOF_2011",
                "title": "Glacial Lakes and Glacial Lake Outburst Floods in Nepal",
                "record_uri": (
                    "https://documents1.worldbank.org/curated/en/"
                    "150061467986261271/pdf/98829-WP-Box393178B-PUBLIC-"
                    "Glacial-lakes-and-glacial-late-outburst-floods-in-Nepal.pdf"
                ),
                "publisher": "ICIMOD and GFDRR/The World Bank",
                "publication_year": 2011,
                "fieldwork_window": "2009-08-24/2009-09-18",
                "rights_note": (
                    "Educational or non-profit reproduction is permitted with "
                    "source acknowledgement; images retain separate restrictions."
                ),
                "methods": [
                    "GPS-positioned echo-sounder bathymetric survey",
                    "topographic and engineering-geological field survey",
                    "100 MHz ground-penetrating-radar survey",
                    "field estimates and adopted NWS-BREACH parameters",
                ],
                "evidence_semantics": (
                    "Historical 2009 field evidence and model inputs; not current "
                    "observations or observed GLOF truth."
                ),
            },
            {
                "source_id": "TSHO_TOPOBATHY_EIDC_2021",
                "title": (
                    "Digital elevation models and bathymetry data of Tsho Rolpa "
                    "glacier lake, Nepal, 2019"
                ),
                "doi": TSHO_TOPOBATHY_DOI,
                "record_uri": (
                    "https://catalogue.ceh.ac.uk/documents/"
                    "8e483692-3b65-41d2-a7fd-5a3cd589a71c"
                ),
                "license": "Open Government Licence v3.0",
                "required_attribution": (
                    "Contains data supplied by UK Centre for Ecology & Hydrology."
                ),
                "observation_date": "2019-05-07",
                "reported_crs": "WGS 84; exact raster CRS requires local inspection",
                "reported_resolution": "0.1 m",
                "methods": [
                    "448 fixed-wing UAV images with ground control points",
                    "boat-mounted ultrasonic lake-bed survey",
                ],
            },
            {
                "source_id": "TSHO_GLOF_SIM_EIDC_2021",
                "title": (
                    "Outburst flood simulations of various dam failure scenarios "
                    "from Tsho Rolpa glacial lake, Nepal, 2020"
                ),
                "doi": TSHO_SIMULATION_DOI,
                "record_uri": (
                    "https://catalogue.ceh.ac.uk/documents/"
                    "f4292d99-de93-4a28-a821-b2a6a826df4c"
                ),
                "license": "Open Government Licence v3.0",
                "required_attribution": (
                    "Contains data supplied by UK Centre for Ecology & Hydrology."
                ),
                "observation_date": "2020-03-31",
                "reported_crs": "WGS 84",
                "reported_resolution": "30 m",
                "methods": [
                    "empirical overtopping breach model",
                    "2-D depth-averaged shallow-water hydrodynamic model",
                    "12 dam-failure scenarios",
                ],
            },
        ],
        "files": [
            {
                "asset_id": "BATHYMETRY_POINTS_CSV",
                "source_id": "TSHO_TOPOBATHY_EIDC_2021",
                "role": "lake_bathymetry_points",
                "url": (
                    f"{topo_root}/Bathymetry_16may/"
                    "Bathymetry_TSHO_ROLPA_16MAY.csv"
                ),
                "relative_path": "topobathymetry/Bathymetry_TSHO_ROLPA_16MAY.csv",
                "expected_bytes": 487796,
                "size_class": "small",
                "download_default": True,
                "sha256": "c30620f1b1c86457a82313d4a0baad13c05a7222e6a18aeffb63081e6ff30436",
                "verified_profile": {
                    "row_count": 6651,
                    "columns": [
                        "PT_ID",
                        "East",
                        "North",
                        "Elev(m)",
                        "No_Sats",
                        "Date",
                        "Time",
                    ],
                    "horizontal_crs": "EPSG:32645",
                    "minimum_elev_field_value_m": -117.35,
                    "maximum_elev_field_value_m": 0.19,
                    "interpretation": (
                        "relative bathymetric level/depth field; absolute vertical "
                        "datum is not established by this CSV alone"
                    ),
                },
            },
            {
                "asset_id": "TOPOBATHY_PROJECTION_PRJ",
                "source_id": "TSHO_TOPOBATHY_EIDC_2021",
                "role": "raster_projection_metadata",
                "url": (
                    f"{topo_root}/Lake_DSM_processed_withGCP/"
                    "TshoRolpa_lake_dam1_transparent_mosaic_group1.prj"
                ),
                "relative_path": (
                    "topobathymetry/"
                    "TshoRolpa_lake_dam1_transparent_mosaic_group1.prj"
                ),
                "expected_bytes": 597,
                "size_class": "small",
                "download_default": True,
                "sha256": "e74846c7698294dc393e6a17d786d49bc9f2c0a6c09fa0f2b54faebb2c196ed4",
                "verified_profile": {
                    "horizontal_crs": "EPSG:32645",
                    "name": "WGS 84 / UTM zone 45N",
                },
            },
            {
                "asset_id": "BREACH_FLOW_SCENARIOS_CSV",
                "source_id": "TSHO_GLOF_SIM_EIDC_2021",
                "role": "reference_breach_depth_and_discharge_time_series",
                "url": f"{simulation_root}/Breach_flow_under_different_GLOF_scenarios.csv",
                "relative_path": "reference_outputs/Breach_flow_under_different_GLOF_scenarios.csv",
                "expected_bytes": 6826914,
                "size_class": "small",
                "download_default": True,
                "sha256": "c28a44fe1e1fa45f4fbba9625607e62c90ea752adfd7312e65c2154f5bf3c08d",
                "verified_profile": {
                    "data_row_count": 5999,
                    "scenario_count": 12,
                    "maximum_discharge_range_m3_s": [469.18, 7744.64],
                    "maximum_breach_flow_depth_range_m": [2.95, 19.07],
                    "header_semantics": (
                        "two-row header with 12 water-depth and 12 discharge series"
                    ),
                },
            },
            {
                "asset_id": "LAKE_BED_DSM_TIF",
                "source_id": "TSHO_TOPOBATHY_EIDC_2021",
                "role": "high_resolution_lake_bed_dtm",
                "url": (
                    f"{topo_root}/Lake_DSM_processed_withGCP/"
                    "DSM_IDW_Lake_bed_mosaic.tif"
                ),
                "relative_path": "topobathymetry/DSM_IDW_Lake_bed_mosaic.tif",
                "expected_bytes": 5249770902,
                "size_class": "very_large",
                "download_default": False,
                "sha256": None,
            },
            {
                "asset_id": "SURFACE_DSM_TIF",
                "source_id": "TSHO_TOPOBATHY_EIDC_2021",
                "role": "high_resolution_surface_dsm",
                "url": (
                    f"{topo_root}/Lake_DSM_processed_withGCP/"
                    "DSM_IDW_mosaic_fill_.tif"
                ),
                "relative_path": "topobathymetry/DSM_IDW_mosaic_fill_.tif",
                "expected_bytes": 5251054162,
                "size_class": "very_large",
                "download_default": False,
                "sha256": None,
            },
            {
                "asset_id": "REFERENCE_MAX_DEPTH_RASTERS",
                "source_id": "TSHO_GLOF_SIM_EIDC_2021",
                "role": "12_scenario_maximum_water_depth_fields",
                "url_pattern": f"{simulation_root}/Maxdepth_Scenario_{{1..12}}.tif",
                "relative_path_pattern": (
                    "reference_outputs/Maxdepth_Scenario_{1..12}.tif"
                ),
                "expected_bytes_each_approx": 200000000,
                "size_class": "large_collection",
                "download_default": False,
                "sha256": None,
            },
            {
                "asset_id": "REFERENCE_MAX_VELOCITY_RASTERS",
                "source_id": "TSHO_GLOF_SIM_EIDC_2021",
                "role": "12_scenario_maximum_velocity_fields",
                "url_pattern": f"{simulation_root}/Maxvelocity_Scenario_{{1..12}}.tif",
                "relative_path_pattern": (
                    "reference_outputs/Maxvelocity_Scenario_{1..12}.tif"
                ),
                "expected_bytes_each_approx": 7300000,
                "size_class": "large_collection",
                "download_default": False,
                "sha256": None,
            },
        ],
        "do_not_commit_data": True,
        "notes": [
            "Large raster assets require an explicit include-large download decision.",
            "Remote metadata verification is not equivalent to local checksum verification.",
            "The reference simulations are model outputs, not observed GLOF truth.",
        ],
    }


def cross_region_intake_schema() -> dict[str, Any]:
    evidence_item = {
        "type": "object",
        "additionalProperties": False,
        "required": ["field", "status", "source_ids", "notes"],
        "properties": {
            "field": {"type": "string", "minLength": 1},
            "status": {"enum": ["ready", "partial", "missing", "not_applicable"]},
            "source_ids": {
                "type": "array",
                "items": {"type": "string", "minLength": 1},
                "uniqueItems": True,
            },
            "notes": {"type": "string", "minLength": 1},
        },
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.org/glof/cross_region_intake_v0.1.json",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "schema_version",
            "site_id",
            "site_name",
            "country",
            "region",
            "selection_status",
            "benchmark_role",
            "spatial_identity",
            "evidence_readiness",
            "source_manifest_path",
            "provenance",
        ],
        "properties": {
            "schema_version": {"const": "0.1"},
            "site_id": {"type": "string", "pattern": "^[A-Z0-9_]+$"},
            "site_name": {"type": "string", "minLength": 1},
            "country": {"type": "string", "minLength": 1},
            "region": {"type": "string", "minLength": 1},
            "selection_status": {
                "enum": ["selected_for_protocol_transfer", "ready", "deferred"]
            },
            "benchmark_role": {
                "enum": ["held_out_test_only", "development", "excluded"]
            },
            "spatial_identity": {
                "type": "object",
                "additionalProperties": False,
                "required": ["centroid_lon", "centroid_lat", "crs", "vertical_datum"],
                "properties": {
                    "centroid_lon": {"type": ["number", "null"]},
                    "centroid_lat": {"type": ["number", "null"]},
                    "crs": {"type": ["string", "null"]},
                    "vertical_datum": {"type": ["string", "null"]},
                },
            },
            "evidence_readiness": {
                "type": "array",
                "items": evidence_item,
                "minItems": 1,
            },
            "source_manifest_path": {"type": "string", "minLength": 1},
            "provenance": {
                "type": "object",
                "additionalProperties": False,
                "required": ["created_at", "decision_method", "limitations"],
                "properties": {
                    "created_at": {"type": "string", "format": "date-time"},
                    "decision_method": {"type": "string", "minLength": 1},
                    "limitations": {
                        "type": "array",
                        "items": {"type": "string", "minLength": 1},
                    },
                },
            },
        },
    }


def tsho_rolpa_intake() -> dict[str, Any]:
    return {
        "schema_version": "0.1",
        "site_id": "TSHO_ROLPA_NPL_2019",
        "site_name": "Tsho Rolpa",
        "country": "Nepal",
        "region": "Rolwaling Himalaya",
        "selection_status": "selected_for_protocol_transfer",
        "benchmark_role": "held_out_test_only",
        "spatial_identity": {
            "centroid_lon": None,
            "centroid_lat": None,
            "crs": "WGS 84 reported; exact local raster CRS pending inspection",
            "vertical_datum": None,
        },
        "evidence_readiness": [
            {
                "field": "topography",
                "status": "partial",
                "source_ids": ["TSHO_TOPOBATHY_EIDC_2021"],
                "notes": "10 cm UAV DSM/DTM is openly indexed but multi-gigabyte files are not downloaded.",
            },
            {
                "field": "bathymetry",
                "status": "ready",
                "source_ids": ["TSHO_TOPOBATHY_EIDC_2021"],
                "notes": "Boat-mounted ultrasonic survey points are directly available as CSV and shapefile.",
            },
            {
                "field": "license",
                "status": "ready",
                "source_ids": [
                    "TSHO_TOPOBATHY_EIDC_2021",
                    "TSHO_GLOF_SIM_EIDC_2021",
                ],
                "notes": "Both core datasets are Open Government Licence v3.0 with required attribution.",
            },
            {
                "field": "vertical_datum",
                "status": "missing",
                "source_ids": ["TSHO_TOPOBATHY_EIDC_2021"],
                "notes": "Catalogue-level metadata does not establish the operational vertical datum.",
            },
            {
                "field": "lake_geometry_and_storage",
                "status": "partial",
                "source_ids": [
                    "ICIMOD_NEPAL_GLOF_2011",
                    "TSHO_TOPOBATHY_EIDC_2021",
                ],
                "notes": "Historical 2009 area, volume, and maximum depth are machine-mapped; harmonization to the 2019 bathymetry and vertical datum remains incomplete.",
            },
            {
                "field": "dam_geometry_and_material",
                "status": "partial",
                "source_ids": ["ICIMOD_NEPAL_GLOF_2011"],
                "notes": "The 2009 geometry, material ranges, model-adopted values, unit anomalies, and missing fields are machine-mapped; current geometry and directly usable cohesion, Cu, saturated density, and void ratio remain unresolved.",
            },
            {
                "field": "trigger_scenarios",
                "status": "missing",
                "source_ids": [],
                "notes": "No observed GLOF trigger; P0 avalanche/landslide hypotheses must be defined without using test outputs.",
            },
            {
                "field": "reference_hydrodynamic_outputs",
                "status": "ready",
                "source_ids": ["TSHO_GLOF_SIM_EIDC_2021"],
                "notes": "12 breach scenarios include breach flow, maximum depth, and maximum velocity outputs.",
            },
            {
                "field": "observed_event_labels",
                "status": "not_applicable",
                "source_ids": [],
                "notes": "Tsho Rolpa has no observed GLOF outcome; transfer claims must remain model-to-model and field-input based.",
            },
            {
                "field": "local_checksums",
                "status": "partial",
                "source_ids": [
                    "TSHO_TOPOBATHY_EIDC_2021",
                    "TSHO_GLOF_SIM_EIDC_2021",
                ],
                "notes": "Three default small assets have verified SHA-256 values; large raster collections remain unverified locally and receipts stay outside Git.",
            },
        ],
        "source_manifest_path": "artifacts/s7/tsho_rolpa_source_manifest_v0.1.json",
        "provenance": {
            "created_at": "2026-12-03T16:00:00+08:00",
            "decision_method": "weighted_public_evidence_and_transfer_value_ranking",
            "limitations": [
                "Candidate scores are transparent planning judgments, not statistical estimates.",
                "The selected case provides open field data and model outputs, not observed GLOF truth.",
                "No Tsho Rolpa sample may enter training or hyperparameter tuning in v0.2.",
            ],
        },
    }


def assess_cross_region_readiness(intake: dict[str, Any]) -> dict[str, Any]:
    schema = cross_region_intake_schema()
    validator = jsonschema.Draft202012Validator(
        schema,
        format_checker=jsonschema.FormatChecker(),
    )
    errors = [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: "
        f"{error.message}"
        for error in sorted(validator.iter_errors(intake), key=str)
    ]
    status_counts = {status: 0 for status in ("ready", "partial", "missing", "not_applicable")}
    for item in intake.get("evidence_readiness", []):
        status_counts[item["status"]] += 1
    applicable = sum(
        count for status, count in status_counts.items() if status != "not_applicable"
    )
    ready = status_counts["ready"]
    blockers = [
        item["field"]
        for item in intake.get("evidence_readiness", [])
        if item["status"] in {"missing", "partial"}
    ]
    checks = {
        "schema_valid": not errors,
        "selected_case_is_test_only": intake.get("benchmark_role") == "held_out_test_only",
        "open_bathymetry_ready": any(
            item["field"] == "bathymetry" and item["status"] == "ready"
            for item in intake.get("evidence_readiness", [])
        ),
        "reference_outputs_ready": any(
            item["field"] == "reference_hydrodynamic_outputs"
            and item["status"] == "ready"
            for item in intake.get("evidence_readiness", [])
        ),
        "limitations_explicit": bool(intake.get("provenance", {}).get("limitations")),
    }
    return {
        "cross_region_id": CROSS_REGION_ID,
        "site_id": intake.get("site_id"),
        "schema_errors": errors,
        "status_counts": status_counts,
        "applicable_requirement_count": applicable,
        "ready_requirement_count": ready,
        "readiness_rate": ready / applicable if applicable else 0.0,
        "blocking_or_partial_fields": blockers,
        "checks": checks,
        "all_intake_checks_passed": all(checks.values()),
        "r021_status": "IN_PROGRESS_DATA_INTAKE_NOT_VALIDATION_COMPLETE",
    }


def benchmark_v02_split_policy() -> dict[str, Any]:
    return {
        "policy_version": "0.1",
        "target_benchmark_version": "0.2",
        "group_keys": ["region_id", "site_id", "source_event_id"],
        "development_sites": ["PALCACOCHA_TOY_PROTOCOL_ONLY"],
        "held_out_test_sites": ["TSHO_ROLPA_NPL_2019"],
        "rules": [
            "All variants, counterfactuals, frames, and model outputs from one site remain in one split.",
            "Tsho Rolpa labels and outputs cannot be used for model fitting, threshold selection, or hyperparameter tuning.",
            "Any preprocessing statistic learned from data must be fit without the Tsho Rolpa held-out site.",
            "Duplicate and near-duplicate spatial assets are grouped by source survey and acquisition date.",
            "Model-output scenarios derived from one breach configuration remain grouped together.",
            "Report protocol transfer separately from observed-event validation because Tsho Rolpa has no observed GLOF label.",
        ],
        "release_gate": [
            "Exact CRS and vertical datum resolved.",
            "Local file hashes recorded outside Git and matched to the source manifest.",
            "Lake and dam variables mapped to the process dictionary with evidence IDs.",
            "Trigger scenarios defined without inspecting held-out response fields.",
            "At least one reference-output scenario maps to shared P2/P3 metrics.",
        ],
    }


def export_cross_region_intake(output_root: Path) -> dict[str, Any]:
    ranked = rank_candidates()
    selected = ranked[0]
    if selected["candidate_id"] != "TSHO_ROLPA_NPL":
        raise RuntimeError("Frozen candidate ranking no longer selects Tsho Rolpa.")
    intake = tsho_rolpa_intake()
    readiness = assess_cross_region_readiness(intake)
    source_manifest = tsho_rolpa_source_manifest()
    schema = cross_region_intake_schema()
    split_policy = benchmark_v02_split_policy()
    comparison = {
        "cross_region_id": CROSS_REGION_ID,
        "scoring_scale": "0=absent_or_unusable, 5=strong_and_directly_reusable",
        "weights": {
            "topobathymetry": 0.25,
            "reference_model_outputs": 0.20,
            "license_and_access": 0.15,
            "observed_event_or_intervention": 0.15,
            "methodological_independence": 0.15,
            "p0_p4_process_fit": 0.10,
        },
        "candidates": ranked,
        "selected_candidate_id": selected["candidate_id"],
        "selection_semantics": (
            "planning_decision_for_protocol_transfer_not_claim_of_best_hazard_case"
        ),
    }
    write_json(output_root / "candidate_comparison_v0.1.json", comparison)
    write_json(output_root / "cross_region_intake_schema_v0.1.json", schema)
    write_json(output_root / "tsho_rolpa_source_manifest_v0.1.json", source_manifest)
    write_json(output_root / "tsho_rolpa_intake_v0.1.json", intake)
    write_json(output_root / "readiness_report_v0.1.json", readiness)
    write_json(output_root / "benchmark_v0.2_split_policy_v0.1.json", split_policy)
    return {
        "candidate_comparison": comparison,
        "schema": schema,
        "source_manifest": source_manifest,
        "intake": intake,
        "readiness_report": readiness,
        "split_policy": split_policy,
    }
