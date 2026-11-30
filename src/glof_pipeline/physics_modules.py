"""Reduced-order physical adapters for the GLOF process chain.

These modules are literature-supported approximations, not calibrated hazard
models.  Each adapter must expose its assumptions and applicability limits.
"""

from __future__ import annotations

import math
from typing import Any

from .base import BaseProcessModule, ModuleExecutionError
from .types import PipelineContext, StageStatus


HEC_RAS_WEIR_REFERENCE = (
    "https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/6.5/"
    "modeling-bridges/hydraulic-computations-through-the-bridge/"
    "high-flow-computations"
)
MCKINNEY_2018_REFERENCE = "https://doi.org/10.5194/nhess-18-1373-2018"
HELLER_HAGER_2010_REFERENCE = (
    "https://doi.org/10.1061/(ASCE)WW.1943-5460.0000037"
)
VAW_211_REFERENCE = (
    "https://ethz.ch/content/dam/ethz/special-interest/baug/vaw/vaw-dam/"
    "documents/das-institut/mitteilungen/2000-2009/211.pdf"
)
ZITTI_2016_REFERENCE = "https://doi.org/10.1002/2016JF003891"


class HellerHagerP1Module(BaseProcessModule):
    """Estimate near-field impulse-wave features from slide impact parameters.

    This adapter implements the Heller-Hager impulse product parameter method
    as documented in VAW Mitteilung 211.  It represents the maximum wave in
    the impact zone, not the wave arriving at a moraine or shoreline.
    """

    stage = "P1"
    module_id = "P1_HELLER_HAGER_IMPULSE_PRODUCT_V0_1"
    label_semantics = "empirical_near_field_estimate_not_validated_hazard_truth"
    evidence = [
        {
            "source_id": "HELLER_HAGER_2010",
            "source_type": "peer_reviewed_primary_study",
            "uri": HELLER_HAGER_2010_REFERENCE,
            "supports": "Impulse product parameter and near-field empirical relations",
        },
        {
            "source_id": "VAW_211",
            "source_type": "official_technical_monograph",
            "uri": VAW_211_REFERENCE,
            "supports": "Equations, variable definitions, and calibration ranges",
        },
        {
            "source_id": "ZITTI_2016",
            "source_type": "peer_reviewed_primary_counterevidence",
            "uri": ZITTI_2016_REFERENCE,
            "supports": "Material and apparatus sensitivity for snow-avalanche impacts",
        },
    ]

    GRAVITY_M_S2 = 9.81
    DOMAIN = {
        "slide_froude_number": (0.86, 6.83),
        "relative_slide_thickness": (0.09, 1.64),
        "relative_slide_mass": (0.11, 10.02),
        "relative_slide_density": (0.59, 1.72),
        "relative_slide_volume": (0.05, 5.94),
        "relative_slide_width": (0.74, 3.33),
        "impulse_product_parameter": (0.17, 8.13),
    }

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        trigger = context.scenario["trigger"]
        lake = context.scenario["environment"]["lake"]
        return {
            "effective_entry_volume_m3": float(
                context.require_output("P0", "effective_entry_volume_m3")
            ),
            "entry_velocity_m_s": float(
                context.require_output("P0", "entry_velocity_m_s")
            ),
            "entry_angle_deg": float(context.require_output("P0", "entry_angle_deg")),
            "entry_density_kg_m3": float(trigger["entry_density_kg_m3"]),
            "entry_width_m": float(trigger["entry_width_m"]),
            "entry_thickness_m": float(trigger["entry_thickness_m"]),
            "impact_water_depth_m": float(lake["impact_water_depth_m"]),
            "water_density_kg_m3": float(lake["water_density_kg_m3"]),
        }

    @staticmethod
    def _positive_finite(value: Any, name: str) -> float:
        rendered = float(value)
        if not math.isfinite(rendered) or rendered <= 0.0:
            raise ModuleExecutionError(f"{name} must be finite and positive.")
        return rendered

    def run_model(self, inputs, context):
        volume = self._positive_finite(
            inputs["effective_entry_volume_m3"], "effective_entry_volume_m3"
        )
        velocity = self._positive_finite(
            inputs["entry_velocity_m_s"], "entry_velocity_m_s"
        )
        thickness = self._positive_finite(
            inputs["entry_thickness_m"], "entry_thickness_m"
        )
        width = self._positive_finite(inputs["entry_width_m"], "entry_width_m")
        depth = self._positive_finite(
            inputs["impact_water_depth_m"], "impact_water_depth_m"
        )
        slide_density = self._positive_finite(
            inputs["entry_density_kg_m3"], "entry_density_kg_m3"
        )
        water_density = self._positive_finite(
            inputs["water_density_kg_m3"], "water_density_kg_m3"
        )
        angle_deg = float(inputs["entry_angle_deg"])
        if not math.isfinite(angle_deg) or not 0.0 < angle_deg < 90.0:
            raise ModuleExecutionError("entry_angle_deg must be finite and between 0 and 90.")

        froude = velocity / math.sqrt(self.GRAVITY_M_S2 * depth)
        relative_thickness = thickness / depth
        relative_mass = slide_density * volume / (
            water_density * width * depth**2
        )
        relative_density = slide_density / water_density
        relative_volume = volume / (width * depth**2)
        relative_width = width / depth
        directional_term = math.cos(math.radians((6.0 / 7.0) * angle_deg))
        if directional_term <= 0.0:
            raise ModuleExecutionError("Impact-angle directional term must be positive.")
        impulse_product = (
            froude
            * relative_thickness**0.5
            * relative_mass**0.25
            * directional_term**0.5
        )

        dimensionless = {
            "slide_froude_number": froude,
            "relative_slide_thickness": relative_thickness,
            "relative_slide_mass": relative_mass,
            "relative_slide_density": relative_density,
            "relative_slide_volume": relative_volume,
            "relative_slide_width": relative_width,
            "impulse_product_parameter": impulse_product,
        }
        domain_checks = {
            name: {
                "value": round(value, 9),
                "minimum": bounds[0],
                "maximum": bounds[1],
                "in_domain": bounds[0] <= value <= bounds[1],
            }
            for name, value in dimensionless.items()
            for bounds in [self.DOMAIN[name]]
        }
        angle_in_domain = 30.0 < angle_deg < 90.0
        domain_checks["entry_angle_deg"] = {
            "value": angle_deg,
            "minimum_exclusive": 30.0,
            "maximum_exclusive": 90.0,
            "in_domain": angle_in_domain,
        }
        all_in_domain = all(item["in_domain"] for item in domain_checks.values())

        maximum_wave_height = (5.0 / 9.0) * impulse_product**0.8 * depth
        maximum_wave_amplitude = (4.0 / 9.0) * impulse_product**0.8 * depth
        maximum_wave_location = 5.5 * impulse_product**0.5 * depth
        maximum_wave_period = (
            9.0
            * impulse_product**0.5
            * math.sqrt(depth / self.GRAVITY_M_S2)
        )

        outputs = {
            "wave_generation": "wave_generated",
            "wave_generation_method": "heller_hager_impulse_product",
            "initial_wave_amplitude_m": round(maximum_wave_amplitude, 6),
            "initial_wave_height_m": round(maximum_wave_height, 6),
            "initial_wave_period_s": round(maximum_wave_period, 6),
            "initial_wave_type": "impulsive",
            "wave_type_classification": "not_further_classified",
            "maximum_wave_location_from_impact_m": round(
                maximum_wave_location, 6
            ),
            "slide_froude_number": round(froude, 9),
            "relative_slide_thickness": round(relative_thickness, 9),
            "relative_slide_mass": round(relative_mass, 9),
            "relative_slide_density": round(relative_density, 9),
            "relative_slide_volume": round(relative_volume, 9),
            "relative_slide_width": round(relative_width, 9),
            "impulse_product_parameter": round(impulse_product, 9),
        }
        uncertainty = {
            "representation": "empirical_model_and_input",
            "quantified_prediction_interval": False,
            "reported_fit_r2": {
                "maximum_wave_amplitude": 0.88,
                "maximum_wave_height": 0.82,
                "maximum_wave_location": 0.23,
                "maximum_wave_period": 0.33,
            },
            "structural_uncertainty": [
                "two_dimensional_prismatic_wave_channel_basis",
                "granular_slide_representation",
                "natural_bathymetry_and_lateral_spreading_not_resolved",
            ],
        }
        applicability = {
            "status": "in_domain" if all_in_domain else "out_of_domain",
            "intended_use": "near_field_screening_and_scenario_generation",
            "domain_checks": domain_checks,
            "output_location_semantics": "maximum_wave_in_slide_impact_zone",
            "not_validated_for": [
                "direct_dam_front_wave_height",
                "complex_three_dimensional_bathymetry",
                "material_specific_snow_ice_rheology",
            ],
        }
        warnings = [
            "P1 output is a near-field maximum and must not be used as dam-front wave height.",
            "The empirical relations originate from idealized wave-channel experiments.",
            "Snow-avalanche experiments report systematic differences from the calibration data set.",
            "Wave-period and maximum-location relations have substantially lower reported fit than wave height.",
        ]
        if not all_in_domain:
            failed = [
                name for name, check in domain_checks.items() if not check["in_domain"]
            ]
            warnings.append("Out-of-domain inputs: " + ", ".join(failed))
        return outputs, uncertainty, applicability, warnings

    def result_status(self, outputs, uncertainty, applicability):
        if applicability.get("status") == "out_of_domain":
            return StageStatus.OUT_OF_DOMAIN
        return StageStatus.SUCCEEDED


class BroadCrestedWeirP3Module(BaseProcessModule):
    """Map a dam-front water-level series to a free-flow overtopping hydrograph.

    The adapter uses the standard SI weir relation Q = C L H**1.5.  ``L`` is
    the effective lateral overflow length, not the crest thickness in the flow
    direction. ``H`` is the upstream energy head above the crest.
    """

    stage = "P3"
    module_id = "P3_BROAD_CRESTED_WEIR_V0_1"
    label_semantics = "reduced_order_physics_estimate_not_validated_hazard_truth"
    evidence = [
        {
            "source_id": "USACE_HEC_RAS_WEIR",
            "source_type": "official_technical_reference",
            "uri": HEC_RAS_WEIR_REFERENCE,
            "supports": "Q = C L H^(3/2), SI coefficient range, energy-head definition",
        },
        {
            "source_id": "MCKINNEY2018",
            "source_type": "peer_reviewed_primary_study",
            "uri": MCKINNEY_2018_REFERENCE,
            "supports": "Impulse-wave process phases and transient-model limitations",
        },
    ]

    REFERENCE_COEFFICIENT_RANGE_SI = (1.38, 1.71)
    GRAVITY_M_S2 = 9.80665

    def __init__(
        self,
        *,
        effective_weir_length_m: float,
        weir_coefficient_si: float = 1.45,
        include_velocity_head: bool = True,
    ) -> None:
        self.effective_weir_length_m = float(effective_weir_length_m)
        self.weir_coefficient_si = float(weir_coefficient_si)
        self.include_velocity_head = bool(include_velocity_head)
        if not math.isfinite(self.effective_weir_length_m) or self.effective_weir_length_m <= 0:
            raise ValueError("effective_weir_length_m must be finite and positive.")
        if not math.isfinite(self.weir_coefficient_si) or self.weir_coefficient_si <= 0:
            raise ValueError("weir_coefficient_si must be finite and positive.")
        super().__init__()

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        dam = context.scenario["environment"]["dam"]
        return {
            "dam_front_water_level_ts": context.require_output(
                "P2", "dam_front_water_level_ts"
            ),
            "dam_front_velocity_ts": context.require_output(
                "P2", "dam_front_velocity_ts"
            ),
            "dam_crest_elevation_m": float(dam["crest_elevation_m"]),
            "effective_weir_length_m": self.effective_weir_length_m,
            "weir_coefficient_si": self.weir_coefficient_si,
            "include_velocity_head": self.include_velocity_head,
            "free_flow_assumed": True,
        }

    @staticmethod
    def _finite(value: Any, name: str) -> float:
        rendered = float(value)
        if not math.isfinite(rendered):
            raise ModuleExecutionError(f"{name} must be finite.")
        return rendered

    @staticmethod
    def _active_interval(
        t0: float,
        h0: float,
        t1: float,
        h1: float,
    ) -> tuple[float, float] | None:
        """Return the linearly interpolated positive-head interval."""

        if h0 <= 0.0 and h1 <= 0.0:
            return None
        if h0 > 0.0 and h1 > 0.0:
            return t0, t1
        if h0 <= 0.0 < h1:
            crossing = t0 + (t1 - t0) * (-h0) / (h1 - h0)
            return crossing, t1
        crossing = t0 + (t1 - t0) * h0 / (h0 - h1)
        return t0, crossing

    def run_model(self, inputs, context):
        level_series = inputs["dam_front_water_level_ts"]
        velocity_series = inputs["dam_front_velocity_ts"]
        if not isinstance(level_series, list) or len(level_series) < 2:
            raise ModuleExecutionError(
                "dam_front_water_level_ts must contain at least two samples."
            )

        velocities: dict[float, float] = {}
        for point in velocity_series:
            time_s = self._finite(point["time_s"], "velocity time_s")
            velocity = self._finite(point["velocity_m_s"], "velocity_m_s")
            if velocity < 0.0:
                raise ModuleExecutionError("velocity_m_s cannot be negative.")
            velocities[time_s] = velocity

        crest = self._finite(inputs["dam_crest_elevation_m"], "dam_crest_elevation_m")
        coefficient = self._finite(inputs["weir_coefficient_si"], "weir_coefficient_si")
        length = self._finite(inputs["effective_weir_length_m"], "effective_weir_length_m")
        discharge_series: list[dict[str, float]] = []
        signed_heads: list[float] = []
        previous_time: float | None = None

        for point in level_series:
            time_s = self._finite(point["time_s"], "water-level time_s")
            if previous_time is not None and time_s <= previous_time:
                raise ModuleExecutionError(
                    "dam_front_water_level_ts time_s values must be strictly increasing."
                )
            previous_time = time_s
            water_level = self._finite(
                point["water_level_elevation_m"], "water_level_elevation_m"
            )
            velocity = velocities.get(time_s)
            if inputs["include_velocity_head"] and velocity is None:
                raise ModuleExecutionError(
                    f"Missing dam-front velocity sample at time_s={time_s}."
                )
            velocity = velocity or 0.0
            velocity_head = (
                velocity**2 / (2.0 * self.GRAVITY_M_S2)
                if inputs["include_velocity_head"]
                else 0.0
            )
            energy_level = water_level + velocity_head
            signed_head = energy_level - crest
            head = max(0.0, signed_head)
            discharge = coefficient * length * head**1.5
            signed_heads.append(signed_head)
            discharge_series.append(
                {
                    "time_s": time_s,
                    "water_level_elevation_m": round(water_level, 6),
                    "velocity_head_m": round(velocity_head, 6),
                    "energy_head_above_crest_m": round(head, 6),
                    "overtopping_depth_m": round(max(0.0, water_level - crest), 6),
                    "discharge_m3_s": round(discharge, 6),
                }
            )

        volume = 0.0
        active_intervals: list[tuple[float, float]] = []
        for index, (left, right) in enumerate(zip(discharge_series, discharge_series[1:])):
            delta_t = right["time_s"] - left["time_s"]
            volume += 0.5 * delta_t * (
                left["discharge_m3_s"] + right["discharge_m3_s"]
            )
            interval = self._active_interval(
                left["time_s"],
                signed_heads[index],
                right["time_s"],
                signed_heads[index + 1],
            )
            if interval is not None:
                active_intervals.append(interval)

        if not active_intervals:
            state = "no_overtopping"
            start_time = None
            end_time = None
            duration = 0.0
        else:
            state = "sustained_overflow" if signed_heads[-1] > 0.0 else "pulse_overtopping"
            start_time = active_intervals[0][0]
            end_time = active_intervals[-1][1]
            duration = sum(end - start for start, end in active_intervals)

        warnings = [
            "Free, unsubmerged weir flow is assumed because no downstream tailwater series is available.",
            "The instantaneous rating curve is a quasi-steady approximation for a transient impulse wave.",
            "No erosion-driven change in crest elevation or effective overflow length is represented.",
            "The effective weir length is a scenario parameter and is not the crest thickness in the flow direction.",
        ]
        coefficient_range = self.REFERENCE_COEFFICIENT_RANGE_SI
        coefficient_in_range = coefficient_range[0] <= coefficient <= coefficient_range[1]
        if not coefficient_in_range:
            warnings.append(
                "The supplied SI weir coefficient is outside the HEC-RAS broad-crested reference range."
            )

        outputs = {
            "overtopping_state": state,
            "overtopping_discharge_ts": discharge_series,
            "overtopping_peak_discharge_m3_s": round(
                max(point["discharge_m3_s"] for point in discharge_series), 6
            ),
            "overtopping_volume_m3": round(volume, 6),
            "overtopping_duration_s": round(duration, 6),
            "overtopping_start_time_s": (
                None if start_time is None else round(start_time, 6)
            ),
            "overtopping_end_time_s": None if end_time is None else round(end_time, 6),
            "overtopping_max_depth_m": round(
                max(point["overtopping_depth_m"] for point in discharge_series), 6
            ),
            "maximum_energy_head_above_crest_m": round(
                max(point["energy_head_above_crest_m"] for point in discharge_series), 6
            ),
        }
        uncertainty = {
            "representation": "structural_and_parameter",
            "weir_coefficient_si": coefficient,
            "reference_coefficient_range_si": list(coefficient_range),
            "coefficient_in_reference_range": coefficient_in_range,
            "quantified_output_interval": False,
            "dominant_structural_assumptions": [
                "quasi_steady_rating_curve",
                "free_unsubmerged_flow",
                "fixed_crest_geometry",
            ],
        }
        applicability = {
            "status": "conditional" if coefficient_in_range else "outside_reference_range",
            "intended_use": "screening_and_scenario_generation",
            "conditions": [
                "broad_crested_overflow_representation",
                "free_unsubmerged_outflow",
                "effective_overflow_length_known",
                "dam_front_water_level_and_velocity_time_series_available",
            ],
            "not_validated_for": [
                "strongly_three_dimensional_runup",
                "vertical_acceleration_dominated_crest_flow",
                "submerged_tailwater_control",
                "erosion_breach_feedback",
            ],
        }
        return outputs, uncertainty, applicability, warnings

