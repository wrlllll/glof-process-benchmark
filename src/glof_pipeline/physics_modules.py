"""Reduced-order physical adapters for the GLOF process chain.

These modules are literature-supported approximations, not calibrated hazard
models.  Each adapter must expose its assumptions and applicability limits.
"""

from __future__ import annotations

import math
from typing import Any

from .base import BaseProcessModule, ModuleExecutionError
from .types import PipelineContext


HEC_RAS_WEIR_REFERENCE = (
    "https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/6.5/"
    "modeling-bridges/hydraulic-computations-through-the-bridge/"
    "high-flow-computations"
)
MCKINNEY_2018_REFERENCE = "https://doi.org/10.5194/nhess-18-1373-2018"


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

