from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

from .serialization import content_hash, write_json


EVIDENCE_PACKAGE_ID = "TSHO_ROLPA_PROCESS_EVIDENCE_V0_1"
SITE_ID = "TSHO_ROLPA_NPL_2019"
REPORT_URI = (
    "https://documents1.worldbank.org/curated/en/150061467986261271/"
    "pdf/98829-WP-Box393178B-PUBLIC-Glacial-lakes-and-glacial-late-"
    "outburst-floods-in-Nepal.pdf"
)
TOPOBATHY_URI = (
    "https://catalogue.ceh.ac.uk/documents/"
    "8e483692-3b65-41d2-a7fd-5a3cd589a71c"
)

TARGET_VARIABLE_IDS = (
    "dem",
    "lake_surface_elevation",
    "lake_area",
    "lake_volume",
    "bathymetry",
    "dam_crest_elevation",
    "dam_freeboard",
    "dam_crest_width",
    "dam_height",
    "dam_upstream_slope",
    "dam_downstream_slope",
    "dam_material_class",
    "dam_grain_size_d50",
    "dam_cohesion",
    "dam_internal_friction_angle",
    "dam_void_ratio",
    "dam_uniformity_coefficient",
    "dam_saturated_density",
    "buried_ice_presence",
    "trigger_type",
    "source_volume",
)

REQUIRED_RECORD_FIELDS = (
    "record_id",
    "site_id",
    "variable_id",
    "stage",
    "quantity_qualifier",
    "evidence_status",
    "value_kind",
    "value",
    "value_min",
    "value_max",
    "unit",
    "original_value",
    "original_unit",
    "observation_start",
    "observation_end",
    "publication_year",
    "temporal_status",
    "evidence_type",
    "source_id",
    "source_uri",
    "source_locator",
    "derivation_method",
    "model_adopted_value",
    "model_adopted_unit",
    "unit_compatibility",
    "use_status",
    "current_observation_claim",
    "limitations",
    "notes",
)


def source_registry() -> dict[str, dict[str, Any]]:
    return {
        "ICIMOD_NEPAL_GLOF_2011": {
            "title": "Glacial Lakes and Glacial Lake Outburst Floods in Nepal",
            "publisher": "ICIMOD and GFDRR/The World Bank",
            "publication_year": 2011,
            "uri": REPORT_URI,
            "fieldwork_window": "2009-08-24/2009-09-18",
            "rights_note": (
                "Educational or non-profit reproduction is permitted with source "
                "acknowledgement; report images retain separate restrictions."
            ),
        },
        "TSHO_TOPOBATHY_EIDC_2021": {
            "title": (
                "Digital elevation models and bathymetry data of Tsho Rolpa "
                "glacier lake, Nepal, 2019"
            ),
            "publisher": "NERC Environmental Information Data Centre",
            "publication_year": 2021,
            "uri": TOPOBATHY_URI,
            "doi": "10.5285/8e483692-3b65-41d2-a7fd-5a3cd589a71c",
            "observation_date": "2019-05-07",
            "license": "Open Government Licence v3.0",
        },
    }


def _record(
    record_id: str,
    variable_id: str,
    *,
    quantity_qualifier: str,
    evidence_status: str,
    value_kind: str,
    value: Any = None,
    value_min: float | None = None,
    value_max: float | None = None,
    unit: str,
    original_value: str,
    original_unit: str,
    observation_start: str | None,
    observation_end: str | None,
    temporal_status: str,
    evidence_type: str,
    source_id: str | None,
    source_uri: str | None,
    source_locator: str,
    derivation_method: str,
    model_adopted_value: Any = None,
    model_adopted_unit: str | None = None,
    unit_compatibility: str,
    use_status: str,
    limitations: list[str],
    notes: str,
) -> dict[str, Any]:
    return {
        "record_id": record_id,
        "site_id": SITE_ID,
        "variable_id": variable_id,
        "stage": "P0",
        "quantity_qualifier": quantity_qualifier,
        "evidence_status": evidence_status,
        "value_kind": value_kind,
        "value": value,
        "value_min": value_min,
        "value_max": value_max,
        "unit": unit,
        "original_value": original_value,
        "original_unit": original_unit,
        "observation_start": observation_start,
        "observation_end": observation_end,
        "publication_year": (
            source_registry().get(source_id, {}).get("publication_year")
            if source_id
            else None
        ),
        "temporal_status": temporal_status,
        "evidence_type": evidence_type,
        "source_id": source_id,
        "source_uri": source_uri,
        "source_locator": source_locator,
        "derivation_method": derivation_method,
        "model_adopted_value": model_adopted_value,
        "model_adopted_unit": model_adopted_unit,
        "unit_compatibility": unit_compatibility,
        "use_status": use_status,
        "current_observation_claim": False,
        "limitations": limitations,
        "notes": notes,
    }


def tsho_rolpa_process_evidence() -> list[dict[str, Any]]:
    survey_start = "2009-08-24"
    survey_end = "2009-09-18"
    report = "ICIMOD_NEPAL_GLOF_2011"
    open_data = "TSHO_TOPOBATHY_EIDC_2021"
    inside_angle = math.degrees(math.atan(1.0 / 4.0))
    outside_angle = math.degrees(math.atan(1.0 / 3.0))
    return [
        _record(
            "TR_DEM_2019_ASSET",
            "dem",
            quantity_qualifier="surface_dsm_asset",
            evidence_status="partial",
            value_kind="asset_reference",
            value="DSM_IDW_mosaic_fill_.tif",
            unit="m",
            original_value="0.1 m UAV-derived surface DSM",
            original_unit="m",
            observation_start="2019-05-07",
            observation_end="2019-05-07",
            temporal_status="historical_observation",
            evidence_type="uav_photogrammetry_derived_asset",
            source_id=open_data,
            source_uri=TOPOBATHY_URI,
            source_locator="EIDC catalogue and indexed SURFACE_DSM_TIF asset",
            derivation_method="UAV photogrammetry with ground control points",
            unit_compatibility="compatible",
            use_status="missing_local_asset",
            limitations=[
                "The approximately 5.25 GB raster is indexed but not downloaded.",
                "The operational vertical datum remains unresolved.",
            ],
            notes="This is a historical 2019 asset, not a current DEM claim.",
        ),
        _record(
            "TR_BATHY_2019_POINTS",
            "bathymetry",
            quantity_qualifier="relative_lake_bed_points",
            evidence_status="available",
            value_kind="asset_reference",
            value="Bathymetry_TSHO_ROLPA_16MAY.csv",
            value_min=-117.35,
            value_max=0.19,
            unit="m",
            original_value="6,651 points; Elev(m) range -117.35 to 0.19",
            original_unit="m",
            observation_start="2019-05-07",
            observation_end="2019-05-07",
            temporal_status="historical_observation",
            evidence_type="boat_mounted_ultrasonic_measurement",
            source_id=open_data,
            source_uri=TOPOBATHY_URI,
            source_locator="EIDC BATHYMETRY_POINTS_CSV; locally hash-verified",
            derivation_method="boat-mounted ultrasonic survey with GNSS positions",
            unit_compatibility="conditional",
            use_status="direct_input_candidate",
            limitations=[
                "Elev(m) is treated as a relative field until its vertical datum is resolved.",
                "Point coverage and shoreline reference must be inspected before gridding.",
            ],
            notes=(
                "The range is a data-profile statistic and is not promoted to an "
                "absolute lake elevation or maximum depth."
            ),
        ),
        _record(
            "TR_BATHY_2009_MAX_DEPTH",
            "bathymetry",
            quantity_qualifier="reported_maximum_lake_depth",
            evidence_status="available",
            value_kind="scalar",
            value=133.5,
            unit="m",
            original_value="133.5",
            original_unit="m",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="echo_sounder_field_measurement",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 7.1, printed p.59 (PDF p.69)",
            derivation_method="Ninglu DS 2008 echo-sounder bathymetric survey",
            unit_compatibility="compatible",
            use_status="crosscheck_only",
            limitations=[
                "Measurements stayed 5-10 m from shore for safety.",
                "The value predates the 2019 open bathymetry by ten years.",
            ],
            notes=(
                "The historical maximum is retained separately from the 2019 "
                "relative point range; their difference is unresolved."
            ),
        ),
        _record(
            "TR_LAKE_AREA_2009_FIELD",
            "lake_area",
            quantity_qualifier="field_survey_lake_area",
            evidence_status="available",
            value_kind="scalar",
            value=1_537_000.0,
            unit="m2",
            original_value="1.537",
            original_unit="sq.km",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="field_survey_derived_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Tsho Rolpa field-investigation text, printed p.48 (PDF p.58)",
            derivation_method="survey shoreline and bathymetric mapping; km2 converted to m2",
            unit_compatibility="compatible",
            use_status="direct_input_candidate",
            limitations=[
                "Historical 2009 geometry must not be presented as current area.",
                "A 2019 shoreline-consistent area has not yet been derived locally.",
            ],
            notes="Table 7.1 rounds the same survey context to 1.54 sq.km.",
        ),
        _record(
            "TR_LAKE_AREA_2009_MODEL",
            "lake_area",
            quantity_qualifier="nws_breach_model_input_area",
            evidence_status="partial",
            value_kind="scalar",
            value=1_530_000.0,
            unit="m2",
            original_value="1.53",
            original_unit="sq.km",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_input",
            evidence_type="field_informed_model_parameter",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1, printed p.64 (PDF p.74)",
            derivation_method="reported model-table value; km2 converted to m2",
            model_adopted_value=1_530_000.0,
            model_adopted_unit="m2",
            unit_compatibility="compatible",
            use_status="model_reference_only",
            limitations=[
                "This rounded model input differs from the 1.537 sq.km field text.",
                "It is not an independent observation.",
            ],
            notes="Kept to reproduce the report model, not to replace the field-derived area.",
        ),
        _record(
            "TR_LAKE_VOLUME_2009_FIELD",
            "lake_volume",
            quantity_qualifier="bathymetry_derived_storage_volume",
            evidence_status="available",
            value_kind="scalar",
            value=85_940_000.0,
            unit="m3",
            original_value="85.94 x 10^6",
            original_unit="cu.m",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="bathymetry_derived_storage",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 7.1, printed p.59 (PDF p.69)",
            derivation_method="GPS-positioned echo-sounder bathymetry integrated to storage",
            unit_compatibility="compatible",
            use_status="crosscheck_only",
            limitations=[
                "Historical 2009 storage must be harmonized with the 2019 bathymetry.",
                "No uncertainty interval is reported in Table 7.1.",
            ],
            notes="The narrative rounds this value to 86 million m3.",
        ),
        _record(
            "TR_LAKE_SURFACE_ELEVATION_GAP",
            "lake_surface_elevation",
            quantity_qualifier="datum_resolved_initial_lake_level",
            evidence_status="gap",
            value_kind="missing",
            unit="m",
            original_value="not resolved",
            original_unit="masl references occur but datum/semantic consistency is unresolved",
            observation_start=None,
            observation_end=None,
            temporal_status="unresolved",
            evidence_type="missing_harmonized_evidence",
            source_id=None,
            source_uri=None,
            source_locator="Cross-source audit of 2009 report and 2019 EIDC assets",
            derivation_method="none",
            unit_compatibility="conditional",
            use_status="missing",
            limitations=[
                "The vertical datum is not established for the 2019 bathymetry CSV.",
                "Dam-top, freeboard, and lake-altitude statements are not combined by inference.",
            ],
            notes="No lake surface elevation is fabricated from dam elevation minus freeboard.",
        ),
        _record(
            "TR_DAM_CREST_ELEVATION_2009_MODEL",
            "dam_crest_elevation",
            quantity_qualifier="nws_breach_dam_top_elevation",
            evidence_status="partial",
            value_kind="scalar",
            value=4546.0,
            unit="m",
            original_value="4546",
            original_unit="masl",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_input",
            evidence_type="field_informed_model_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1, printed p.64 (PDF p.74)",
            derivation_method="reported dam-top elevation",
            unit_compatibility="conditional",
            use_status="model_reference_only",
            limitations=[
                "The report says metres above sea level but does not specify a geodetic datum.",
                "It is not aligned to the 2019 relative bathymetry field.",
            ],
            notes="Historical model geometry; not a present-day surveyed crest claim.",
        ),
        _record(
            "TR_DAM_FREEBOARD_2009_FIELD",
            "dam_freeboard",
            quantity_qualifier="reported_outlet_freeboard",
            evidence_status="available",
            value_kind="scalar",
            value=5.0,
            unit="m",
            original_value="5",
            original_unit="m",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="field_survey_derived_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 7.1 and hazard text, printed pp.59-61 (PDF pp.69-71)",
            derivation_method="reported field-survey freeboard",
            unit_compatibility="compatible",
            use_status="crosscheck_only",
            limitations=[
                "Freeboard is historical and may be sensitive to local low points.",
                "A current crest and water-surface profile is not available here.",
            ],
            notes="The report describes vulnerability to approximately 5 m overtopping waves.",
        ),
        _record(
            "TR_DAM_CREST_WIDTH_2009_FIELD",
            "dam_crest_width",
            quantity_qualifier="reported_dam_crest_width",
            evidence_status="available",
            value_kind="scalar",
            value=50.0,
            unit="m",
            original_value="50",
            original_unit="m",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="field_survey_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Tables 7.1 and 8.1, printed pp.59 and 64",
            derivation_method="reported moraine/dam width",
            model_adopted_value=50.0,
            model_adopted_unit="m",
            unit_compatibility="compatible",
            use_status="crosscheck_only",
            limitations=[
                "The spatial location and width-definition profile are not supplied as machine data.",
                "The value is historical.",
            ],
            notes="The same 50 m value appears in the physical and model-input tables.",
        ),
        _record(
            "TR_DAM_HEIGHT_2009_MORPHOLOGICAL",
            "dam_height",
            quantity_qualifier="morphological_moraine_height",
            evidence_status="available",
            value_kind="scalar",
            value=216.0,
            unit="m",
            original_value="216",
            original_unit="m",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="field_survey_morphology",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 7.1, printed p.59 (PDF p.69)",
            derivation_method="reported physical dam/moraine height",
            unit_compatibility="compatible",
            use_status="context_only",
            limitations=[
                "This landscape-scale height is not the NWS-BREACH effective erodible height.",
                "The exact reference points are not machine-readable.",
            ],
            notes="Kept separate from the 20 m model top-minus-bottom height.",
        ),
        _record(
            "TR_DAM_HEIGHT_2009_MODEL_EFFECTIVE",
            "dam_height",
            quantity_qualifier="nws_breach_effective_top_minus_bottom",
            evidence_status="partial",
            value_kind="derived_scalar",
            value=20.0,
            unit="m",
            original_value="4546 - 4526",
            original_unit="masl difference",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_input",
            evidence_type="derived_model_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1, printed p.64 (PDF p.74)",
            derivation_method="dam top elevation minus dam bottom elevation",
            model_adopted_value=20.0,
            model_adopted_unit="m",
            unit_compatibility="compatible",
            use_status="model_reference_only",
            limitations=[
                "This effective model height must not replace the 216 m morphological height.",
                "The report also derives a 20 m breach height for its model result.",
            ],
            notes="Semantic qualifier prevents two different dam-height concepts from being merged.",
        ),
        _record(
            "TR_DAM_UPSTREAM_SLOPE_2009_MODEL",
            "dam_upstream_slope",
            quantity_qualifier="inside_slope_converted_to_angle",
            evidence_status="partial",
            value_kind="derived_scalar",
            value=round(inside_angle, 6),
            unit="degree",
            original_value="1:4",
            original_unit="vertical:horizontal ratio",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_input",
            evidence_type="field_informed_model_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1 dam inside slope, printed p.64 (PDF p.74)",
            derivation_method="atan(1/4) converted from inside slope to degrees",
            unit_compatibility="compatible",
            use_status="model_reference_only",
            limitations=[
                "Inside is mapped to upstream/lake-facing slope by geomorphic interpretation.",
                "The report does not provide a machine-readable cross-section.",
            ],
            notes="Converted value is derived, not a separately measured angular observation.",
        ),
        _record(
            "TR_DAM_DOWNSTREAM_SLOPE_2009_MODEL",
            "dam_downstream_slope",
            quantity_qualifier="outside_slope_converted_to_angle",
            evidence_status="partial",
            value_kind="derived_scalar",
            value=round(outside_angle, 6),
            unit="degree",
            original_value="1:3",
            original_unit="vertical:horizontal ratio",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_input",
            evidence_type="field_informed_model_geometry",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1 dam outside slope, printed p.64 (PDF p.74)",
            derivation_method="atan(1/3) converted from outside slope to degrees",
            unit_compatibility="compatible",
            use_status="model_reference_only",
            limitations=[
                "Outside is mapped to downstream slope by geomorphic interpretation.",
                "The report does not provide a machine-readable cross-section.",
            ],
            notes="Converted value is derived, not a separately measured angular observation.",
        ),
        _record(
            "TR_DAM_MATERIAL_CLASS_2009_GPR",
            "dam_material_class",
            quantity_qualifier="end_moraine_material_label",
            evidence_status="available",
            value_kind="category",
            value="noncohesive",
            unit="none",
            original_value="coarse and very coarse unconsolidated materials",
            original_unit="qualitative",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="gpr_supported_expert_label",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Geophysical investigation, printed p.50 (PDF p.60)",
            derivation_method="map report description to dictionary enum noncohesive",
            unit_compatibility="not_applicable",
            use_status="direct_input_candidate",
            limitations=[
                "The enum mapping compresses spatially heterogeneous moraine material.",
                "Large boulders and medium-coarse layers are not represented by one class.",
            ],
            notes="The label is evidence-backed but remains a categorical expert mapping.",
        ),
        _record(
            "TR_DAM_D50_2009_RANGE",
            "dam_grain_size_d50",
            quantity_qualifier="surface_material_d50_range",
            evidence_status="available",
            value_kind="interval_with_model_adoption",
            value_min=0.005,
            value_max=0.015,
            unit="m",
            original_value="5-15; # adopted value 10",
            original_unit="mm",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation_with_model_adoption",
            evidence_type="field_estimate_with_model_adoption",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Methods printed p.37 and Table 8.1 printed p.64",
            derivation_method="millimetres converted to metres",
            model_adopted_value=0.010,
            model_adopted_unit="m",
            unit_compatibility="compatible",
            use_status="crosscheck_only",
            limitations=[
                "The report describes surface-material size properties as estimated.",
                "The adopted 10 mm centre is a model input, not an independent measurement.",
            ],
            notes="Range and # model value are stored separately in the same record.",
        ),
        _record(
            "TR_DAM_COHESION_2009_UNIT_ANOMALY",
            "dam_cohesion",
            quantity_qualifier="reported_cohesiveness_parameter",
            evidence_status="partial",
            value_kind="reported_value_not_convertible",
            unit="Pa",
            original_value="0",
            original_unit="kN/m3",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_context",
            evidence_type="reported_parameter_with_dimensional_anomaly",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1, printed p.64 (PDF p.74)",
            derivation_method="no conversion; source unit is dimensionally incompatible with cohesion",
            unit_compatibility="incompatible",
            use_status="not_directly_usable",
            limitations=[
                "The source reports kN/m3, while the process dictionary requires stress in Pa.",
                "A zero with an incompatible unit is not silently reinterpreted as 0 Pa.",
            ],
            notes="Requires confirmation from an original geotechnical source or a corrected table.",
        ),
        _record(
            "TR_DAM_FRICTION_ANGLE_2009_RANGE",
            "dam_internal_friction_angle",
            quantity_qualifier="reported_friction_angle_range",
            evidence_status="available",
            value_kind="interval_with_model_adoption",
            value_min=30.0,
            value_max=40.0,
            unit="degree",
            original_value="30-40; # adopted value 35",
            original_unit="degree",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation_with_model_adoption",
            evidence_type="field_angle_measurement_with_model_adoption",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Methods printed p.37 and Table 8.1 printed p.64",
            derivation_method="angles of repose measured at several slope locations",
            model_adopted_value=35.0,
            model_adopted_unit="degree",
            unit_compatibility="compatible",
            use_status="crosscheck_only",
            limitations=[
                "Angle of repose is used as a proxy for internal friction angle.",
                "The adopted 35 degree value is explicitly marked as a breach-model value.",
            ],
            notes="Historical range retained; no current geotechnical test is claimed.",
        ),
        _record(
            "TR_DAM_VOID_RATIO_GAP",
            "dam_void_ratio",
            quantity_qualifier="site_specific_void_ratio",
            evidence_status="gap",
            value_kind="missing",
            unit="none",
            original_value="method says void ratios were estimated; no Tsho Rolpa value tabulated",
            original_unit="none",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_method_without_value",
            evidence_type="reported_method_missing_site_value",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Engineering geology methods, printed p.37 (PDF p.47)",
            derivation_method="none",
            unit_compatibility="not_applicable",
            use_status="missing",
            limitations=["No site-specific numeric void ratio was found in the report."],
            notes="The porosity range in Table 8.1 is not silently converted to void ratio.",
        ),
        _record(
            "TR_DAM_UNIFORMITY_COEFFICIENT_GAP",
            "dam_uniformity_coefficient",
            quantity_qualifier="d60_over_d10_uniformity_coefficient",
            evidence_status="gap",
            value_kind="proxy_not_equivalent",
            unit="none",
            original_value="d90/d30 = # adopted value 225",
            original_unit="ratio",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_model_context",
            evidence_type="non_equivalent_grain_size_ratio",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Table 8.1, printed p.64 (PDF p.74)",
            derivation_method="none; d90/d30 is not Cu=d60/d10",
            model_adopted_value=225.0,
            model_adopted_unit="d90/d30 ratio",
            unit_compatibility="incompatible",
            use_status="not_directly_usable",
            limitations=[
                "The process dictionary defines Cu as d60/d10.",
                "The report supplies d90/d30 and cannot establish Cu without a grain-size curve.",
            ],
            notes="The value 225 is retained only as a non-equivalent model-context proxy.",
        ),
        _record(
            "TR_DAM_SATURATED_DENSITY_GAP",
            "dam_saturated_density",
            quantity_qualifier="saturated_material_density",
            evidence_status="gap",
            value_kind="proxy_not_equivalent",
            unit="kg_per_m3",
            original_value="17-20; # adopted unit weight 18",
            original_unit="kN/m3",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_subjective_estimate_with_model_adoption",
            evidence_type="subjective_bulk_unit_weight_proxy",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Methods printed p.37 and Table 8.1 printed p.64",
            derivation_method="not converted because saturation state and density definition are unresolved",
            model_adopted_value=18.0,
            model_adopted_unit="kN/m3",
            unit_compatibility="incompatible",
            use_status="not_directly_usable",
            limitations=[
                "The report explicitly says unit weights were estimated subjectively.",
                "Bulk unit weight is not automatically saturated density.",
            ],
            notes="No kg/m3 value is created by dividing by gravity without material-state evidence.",
        ),
        _record(
            "TR_BURIED_ICE_2009_GPR",
            "buried_ice_presence",
            quantity_qualifier="northwestern_end_moraine_dead_ice",
            evidence_status="available",
            value_kind="category",
            value="present",
            value_min=14.5,
            value_max=17.0,
            unit="none",
            original_value="dead ice upper contact 14.5-17 m below surface",
            original_unit="m below surface",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="historical_observation",
            evidence_type="ground_penetrating_radar_observation",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="Geophysical investigation, printed p.50 (PDF p.60)",
            derivation_method="100 MHz RAMAC GPR survey and radarogram interpretation",
            unit_compatibility="not_applicable",
            use_status="direct_input_candidate",
            limitations=[
                "Presence is spatially localized to the surveyed northwestern section.",
                "The observation is historical and does not establish current ice geometry.",
            ],
            notes="Depth range is contextual metadata; the variable itself is categorical.",
        ),
        _record(
            "TR_TRIGGER_2009_HYPOTHESIS",
            "trigger_type",
            quantity_qualifier="potential_external_trigger",
            evidence_status="partial",
            value_kind="hypothesis_category",
            value="ice_avalanche_or_debris_slide",
            unit="none",
            original_value="hanging glaciers, debris flow, or slides could generate a wave",
            original_unit="qualitative",
            observation_start=survey_start,
            observation_end=survey_end,
            temporal_status="hypothesis_not_observation",
            evidence_type="field_informed_hazard_hypothesis",
            source_id=report,
            source_uri=REPORT_URI,
            source_locator="GLOF triggers and hazard discussion, printed p.61 (PDF p.71)",
            derivation_method="map potential mechanisms to process trigger category",
            unit_compatibility="not_applicable",
            use_status="scenario_hypothesis_only",
            limitations=[
                "No Tsho Rolpa GLOF trigger event was observed.",
                "The report could not judge hanging-glacier stability during the survey.",
            ],
            notes="This record cannot be used as an observed event label.",
        ),
        _record(
            "TR_SOURCE_VOLUME_GAP",
            "source_volume",
            quantity_qualifier="trigger_mass_volume",
            evidence_status="gap",
            value_kind="missing",
            unit="m3",
            original_value="not reported",
            original_unit="none",
            observation_start=None,
            observation_end=None,
            temporal_status="unresolved",
            evidence_type="missing_trigger_evidence",
            source_id=None,
            source_uri=None,
            source_locator="2009 report trigger discussion and 2019 open-data catalogue",
            derivation_method="none",
            unit_compatibility="not_applicable",
            use_status="missing",
            limitations=[
                "No observed or surveyed ice/rock/debris source volume is available.",
                "A trigger-volume scenario must be pre-registered without held-out outputs.",
            ],
            notes="No volume is inferred from the public breach hydrographs.",
        ),
    ]


def load_process_dictionary(path: Path) -> dict[str, dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {row["variable_id"]: row for row in rows}


def assess_evidence_quality(
    records: list[dict[str, Any]],
    variable_dictionary: dict[str, dict[str, str]],
) -> dict[str, Any]:
    sources = source_registry()
    ids = [record.get("record_id") for record in records]
    covered = {record.get("variable_id") for record in records}
    missing_fields = {
        record.get("record_id", f"row_{index}"): [
            field for field in REQUIRED_RECORD_FIELDS if field not in record
        ]
        for index, record in enumerate(records)
    }
    missing_fields = {
        record_id: fields for record_id, fields in missing_fields.items() if fields
    }
    known_variable_ids = all(
        record.get("variable_id") in variable_dictionary for record in records
    )
    stage_matches = all(
        variable_dictionary.get(record.get("variable_id"), {}).get("stage")
        == record.get("stage")
        for record in records
    )
    normalized_unit_matches = all(
        variable_dictionary.get(record.get("variable_id"), {}).get("unit")
        == record.get("unit")
        for record in records
    )
    known_sources = all(
        record.get("source_id") is None or record.get("source_id") in sources
        for record in records
    )
    no_current_claims = all(
        record.get("current_observation_claim") is False for record in records
    )
    gaps = {
        record["variable_id"]
        for record in records
        if record.get("evidence_status") == "gap"
    }
    density = next(
        record
        for record in records
        if record["record_id"] == "TR_DAM_SATURATED_DENSITY_GAP"
    )
    uniformity = next(
        record
        for record in records
        if record["record_id"] == "TR_DAM_UNIFORMITY_COEFFICIENT_GAP"
    )
    cohesion = next(
        record
        for record in records
        if record["record_id"] == "TR_DAM_COHESION_2009_UNIT_ANOMALY"
    )
    model_values_labeled = all(
        record.get("model_adopted_value") is None
        or "model" in record.get("temporal_status", "")
        or "model" in record.get("evidence_type", "")
        or "model" in record.get("notes", "").lower()
        for record in records
    )
    checks = {
        "required_record_fields_present": not missing_fields,
        "record_ids_unique": len(ids) == len(set(ids)),
        "variable_ids_exist_in_dictionary": known_variable_ids,
        "stage_matches_dictionary": stage_matches,
        "normalized_units_match_dictionary": normalized_unit_matches,
        "sources_registered": known_sources,
        "target_variable_coverage_complete": set(TARGET_VARIABLE_IDS) <= covered,
        "no_record_claims_current_observation": no_current_claims,
        "subjective_unit_weight_not_promoted_to_saturated_density": (
            density["evidence_status"] == "gap"
            and density["use_status"] == "not_directly_usable"
            and "subjective" in density["evidence_type"]
        ),
        "d90_d30_not_mislabeled_as_uniformity_coefficient": (
            uniformity["evidence_status"] == "gap"
            and uniformity["use_status"] == "not_directly_usable"
            and "not Cu=d60/d10" in uniformity["derivation_method"]
        ),
        "cohesion_dimensional_anomaly_explicit": (
            cohesion["unit_compatibility"] == "incompatible"
            and cohesion["use_status"] == "not_directly_usable"
        ),
        "model_adopted_values_are_labeled": model_values_labeled,
    }
    status_counts = Counter(record["evidence_status"] for record in records)
    temporal_counts = Counter(record["temporal_status"] for record in records)
    use_counts = Counter(record["use_status"] for record in records)
    unit_counts = Counter(record["unit_compatibility"] for record in records)
    warnings = [
        {
            "code": "HISTORICAL_NOT_CURRENT",
            "message": (
                "All dated field evidence is from 2009 or 2019; none is labeled as "
                "a current 2026 observation."
            ),
        },
        {
            "code": "VERTICAL_DATUM_UNRESOLVED",
            "message": (
                "The 2019 relative bathymetry cannot yet be aligned to the report's "
                "masl geometry."
            ),
        },
        {
            "code": "BATHYMETRY_CROSS_SOURCE_TENSION",
            "message": (
                "The 2009 reported maximum depth is 133.5 m while the 2019 CSV "
                "Elev(m) minimum is -117.35; coverage and datum must be resolved "
                "before interpreting the difference."
            ),
        },
        {
            "code": "DAM_HEIGHT_SEMANTIC_SPLIT",
            "message": (
                "The 216 m morphological dam height and 20 m NWS-BREACH effective "
                "top-minus-bottom height are distinct quantities."
            ),
        },
        {
            "code": "MATERIAL_PROXY_LIMITS",
            "message": (
                "Cohesion, uniformity coefficient, saturated density, and void ratio "
                "remain unusable or missing for the current process interface."
            ),
        },
        {
            "code": "TRIGGER_IS_HYPOTHETICAL",
            "message": (
                "Ice-avalanche/debris-slide mechanisms are hazard hypotheses, not "
                "an observed Tsho Rolpa event label."
            ),
        },
    ]
    return {
        "evidence_package_id": EVIDENCE_PACKAGE_ID,
        "site_id": SITE_ID,
        "record_count": len(records),
        "target_variable_count": len(TARGET_VARIABLE_IDS),
        "covered_target_variable_count": len(set(TARGET_VARIABLE_IDS) & covered),
        "evidence_status_counts": dict(sorted(status_counts.items())),
        "temporal_status_counts": dict(sorted(temporal_counts.items())),
        "use_status_counts": dict(sorted(use_counts.items())),
        "unit_compatibility_counts": dict(sorted(unit_counts.items())),
        "gap_variable_ids": sorted(gaps),
        "missing_record_fields": missing_fields,
        "checks": checks,
        "all_structural_and_semantic_checks_passed": all(checks.values()),
        "ready_for_current_site_simulation": False,
        "readiness_decision": (
            "EVIDENCE_MAPPING_COMPLETE_INPUT_HARMONIZATION_AND_TRIGGER_STILL_INCOMPLETE"
        ),
        "warnings": warnings,
    }


def _csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple, bool)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_evidence_csv(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(REQUIRED_RECORD_FIELDS))
        writer.writeheader()
        for record in records:
            writer.writerow({field: _csv_value(record[field]) for field in REQUIRED_RECORD_FIELDS})
    temporary.replace(path)


def export_tsho_evidence(
    output_root: Path,
    variable_dictionary_path: Path,
) -> dict[str, Any]:
    records = tsho_rolpa_process_evidence()
    variable_dictionary = load_process_dictionary(variable_dictionary_path)
    quality = assess_evidence_quality(records, variable_dictionary)
    package = {
        "schema_version": "0.1",
        "evidence_package_id": EVIDENCE_PACKAGE_ID,
        "site_id": SITE_ID,
        "target_scope": "P0 lake, moraine-dam, material, and trigger evidence",
        "sources": source_registry(),
        "temporal_policy": (
            "Dated values remain historical; model-adopted and subjective values are "
            "never promoted to present-day observations."
        ),
        "records": records,
    }
    package["content_sha256"] = content_hash(package)
    write_json(output_root / "tsho_rolpa_process_evidence_v0.1.json", package)
    write_evidence_csv(output_root / "tsho_rolpa_process_evidence_v0.1.csv", records)
    write_json(output_root / "tsho_rolpa_process_evidence_quality_v0.1.json", quality)
    return {"package": package, "quality_report": quality}
