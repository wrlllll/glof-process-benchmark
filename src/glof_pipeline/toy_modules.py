"""Deterministic toy modules for testing workflow mechanics.

The equations in this file are deliberately simple architecture-test functions.
They are not calibrated physical models and must never be used as hazard labels.
"""

from __future__ import annotations

import math
from typing import Any

from .base import BaseProcessModule, ModuleExecutionError
from .types import PipelineContext


TOY_APPLICABILITY = {
    "status": "unknown",
    "reason": "Deterministic software architecture test; no physical validity domain claimed.",
}


class ToyP0TriggerModule(BaseProcessModule):
    stage = "P0"
    module_id = "P0_TOY_TRIGGER_V0_1"

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        trigger = context.scenario["trigger"]
        environment = context.scenario["environment"]
        return {
            "trigger_type": trigger["type"],
            "source_volume_m3": float(trigger["source_volume_m3"]),
            "effective_entry_volume_m3": float(trigger["effective_entry_volume_m3"]),
            "entry_velocity_m_s": float(trigger["entry_velocity_m_s"]),
            "entry_angle_deg": float(trigger.get("entry_angle_deg", 45.0)),
            "lake_surface_elevation_m": float(environment["lake"]["surface_elevation_m"]),
            "dam_crest_elevation_m": float(environment["dam"]["crest_elevation_m"]),
            "dam_freeboard_m": float(environment["dam"]["freeboard_m"]),
        }

    def run_model(self, inputs, context):
        if inputs["effective_entry_volume_m3"] > inputs["source_volume_m3"]:
            raise ModuleExecutionError("Effective entry volume cannot exceed source volume.")
        if inputs["entry_velocity_m_s"] <= 0:
            raise ModuleExecutionError("Entry velocity must be positive.")
        outputs = {
            "trigger_validity": "valid_entry",
            "trigger_type": inputs["trigger_type"],
            "effective_entry_volume_m3": inputs["effective_entry_volume_m3"],
            "entry_velocity_m_s": inputs["entry_velocity_m_s"],
            "entry_angle_deg": inputs["entry_angle_deg"],
        }
        uncertainty = {
            "dominant_inputs": ["effective_entry_volume_m3", "entry_velocity_m_s"],
            "representation": "inherited_from_scenario",
        }
        return outputs, uncertainty, TOY_APPLICABILITY, []


class ToyP1WaveGenerationModule(BaseProcessModule):
    stage = "P1"
    module_id = "P1_TOY_WAVE_V0_1"

    def __init__(self, amplitude_factor: float = 24.0) -> None:
        self.amplitude_factor = amplitude_factor
        super().__init__()

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        return {
            "effective_entry_volume_m3": float(
                context.require_output("P0", "effective_entry_volume_m3")
            ),
            "entry_velocity_m_s": float(context.require_output("P0", "entry_velocity_m_s")),
            "entry_angle_deg": float(context.require_output("P0", "entry_angle_deg")),
            "amplitude_factor": self.amplitude_factor,
        }

    def run_model(self, inputs, context):
        volume_term = (inputs["effective_entry_volume_m3"] / 1_000_000.0) ** (1.0 / 3.0)
        velocity_term = math.sqrt(inputs["entry_velocity_m_s"] / 20.0)
        angle_term = max(0.2, math.sin(math.radians(inputs["entry_angle_deg"])))
        amplitude = inputs["amplitude_factor"] * volume_term * velocity_term * angle_term
        period = 10.0 + 0.5 * amplitude
        outputs = {
            "wave_generation": "wave_generated",
            "initial_wave_amplitude_m": round(amplitude, 6),
            "initial_wave_height_m": round(2.0 * amplitude, 6),
            "initial_wave_period_s": round(period, 6),
            "initial_wave_type": "impulsive",
        }
        uncertainty = {
            "representation": "unknown",
            "warning": "Toy equation only; replace with a literature-supported P1 adapter.",
        }
        return outputs, uncertainty, TOY_APPLICABILITY, [
            "P1 output is synthetic and must not be interpreted as a physical prediction."
        ]


class ToyP2PropagationModule(BaseProcessModule):
    stage = "P2"
    module_id = "P2_TOY_PROPAGATION_V0_1"

    def __init__(self, attenuation: float = 0.72, arrival_time_s: float = 45.0) -> None:
        self.attenuation = attenuation
        self.arrival_time_s = arrival_time_s
        super().__init__()

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        lake = context.scenario["environment"]["lake"]
        return {
            "initial_wave_amplitude_m": float(
                context.require_output("P1", "initial_wave_amplitude_m")
            ),
            "initial_wave_period_s": float(
                context.require_output("P1", "initial_wave_period_s")
            ),
            "lake_surface_elevation_m": float(lake["surface_elevation_m"]),
            "attenuation": self.attenuation,
            "arrival_time_s": self.arrival_time_s,
        }

    def run_model(self, inputs, context):
        peak_increment = inputs["initial_wave_amplitude_m"] * inputs["attenuation"]
        sigma = max(5.0, inputs["initial_wave_period_s"] / 2.0)
        level_series = []
        velocity_series = []
        for time_s in range(0, 121, 5):
            gaussian = math.exp(
                -0.5 * ((time_s - inputs["arrival_time_s"]) / sigma) ** 2
            )
            increment = peak_increment * gaussian
            velocity = 0.35 * math.sqrt(max(increment, 0.0))
            level_series.append(
                {
                    "time_s": float(time_s),
                    "level_increment_m": round(increment, 6),
                    "water_level_elevation_m": round(
                        inputs["lake_surface_elevation_m"] + increment, 6
                    ),
                }
            )
            velocity_series.append(
                {"time_s": float(time_s), "velocity_m_s": round(velocity, 6)}
            )
        outputs = {
            "dam_front_response": "wave_reached",
            "dam_front_arrival_time_s": inputs["arrival_time_s"],
            "dam_front_max_level_increment_m": round(peak_increment, 6),
            "dam_front_water_level_ts": level_series,
            "dam_front_velocity_ts": velocity_series,
        }
        uncertainty = {
            "representation": "unknown",
            "dominant_assumption": "fixed attenuation and Gaussian pulse",
        }
        return outputs, uncertainty, TOY_APPLICABILITY, [
            "P2 time series is synthetic and exists to test module interfaces and visualization."
        ]


class ToyP3OvertoppingModule(BaseProcessModule):
    stage = "P3"
    module_id = "P3_TOY_OVERTOPPING_V0_1"

    def __init__(self, discharge_coefficient: float = 1.7) -> None:
        self.discharge_coefficient = discharge_coefficient
        super().__init__()

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        dam = context.scenario["environment"]["dam"]
        return {
            "dam_front_water_level_ts": context.require_output(
                "P2", "dam_front_water_level_ts"
            ),
            "dam_crest_elevation_m": float(dam["crest_elevation_m"]),
            "dam_crest_width_m": float(dam.get("crest_width_m", 1.0)),
            "discharge_coefficient": self.discharge_coefficient,
        }

    def run_model(self, inputs, context):
        discharge_series = []
        for point in inputs["dam_front_water_level_ts"]:
            excess = max(
                0.0,
                float(point["water_level_elevation_m"]) - inputs["dam_crest_elevation_m"],
            )
            discharge = (
                inputs["discharge_coefficient"]
                * inputs["dam_crest_width_m"]
                * excess**1.5
            )
            discharge_series.append(
                {
                    "time_s": float(point["time_s"]),
                    "overtopping_depth_m": round(excess, 6),
                    "discharge_m3_s": round(discharge, 6),
                }
            )
        active = [point for point in discharge_series if point["discharge_m3_s"] > 0.0]
        if active:
            state = "pulse_overtopping"
            duration = active[-1]["time_s"] - active[0]["time_s"]
        else:
            state = "no_overtopping"
            duration = 0.0
        volume = 0.0
        for left, right in zip(discharge_series, discharge_series[1:]):
            delta_t = right["time_s"] - left["time_s"]
            volume += 0.5 * delta_t * (
                left["discharge_m3_s"] + right["discharge_m3_s"]
            )
        outputs = {
            "overtopping_state": state,
            "overtopping_discharge_ts": discharge_series,
            "overtopping_peak_discharge_m3_s": round(
                max(point["discharge_m3_s"] for point in discharge_series), 6
            ),
            "overtopping_volume_m3": round(volume, 6),
            "overtopping_duration_s": round(duration, 6),
            "overtopping_max_depth_m": round(
                max(point["overtopping_depth_m"] for point in discharge_series), 6
            ),
        }
        uncertainty = {
            "representation": "unknown",
            "dominant_assumption": "toy broad-crested discharge relationship",
        }
        return outputs, uncertainty, TOY_APPLICABILITY, [
            "P3 calculation is an architecture test and is not validated for transient impulse waves."
        ]


class ToyP4ErosionModule(BaseProcessModule):
    stage = "P4"
    module_id = "P4_TOY_EROSION_V0_1"

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        dam = context.scenario["environment"]["dam"]
        return {
            "overtopping_state": context.require_output("P3", "overtopping_state"),
            "overtopping_peak_discharge_m3_s": float(
                context.require_output("P3", "overtopping_peak_discharge_m3_s")
            ),
            "overtopping_volume_m3": float(
                context.require_output("P3", "overtopping_volume_m3")
            ),
            "overtopping_duration_s": float(
                context.require_output("P3", "overtopping_duration_s")
            ),
            "dam_material_class": dam["material_class"],
            "buried_ice_presence": dam.get("buried_ice_presence", "unknown"),
        }

    def run_model(self, inputs, context):
        warnings = [
            "P4 is a toy screening rule; it does not model erosion feedback or breach growth."
        ]
        if inputs["overtopping_state"] == "no_overtopping":
            erosion_state = "none"
            erosion_probability = 0.0
            breach_formed = False
        else:
            score = (
                inputs["overtopping_volume_m3"] / 50_000.0
                + inputs["overtopping_peak_discharge_m3_s"] / 5_000.0
                + inputs["overtopping_duration_s"] / 300.0
            )
            if score < 1.0:
                erosion_state = "local_erosion"
                breach_formed = False
            elif score < 3.0:
                erosion_state = "sustained_erosion"
                breach_formed = False
            else:
                erosion_state = "breach_formed"
                breach_formed = True
            erosion_probability = min(0.95, 0.15 + 0.2 * score)
        confidence = "low"
        if inputs["dam_material_class"] == "unknown":
            warnings.append("Dam material is unknown; P4 confidence is downgraded.")
        outputs = {
            "erosion_state": erosion_state,
            "erosion_probability": round(erosion_probability, 6),
            "breach_formed": breach_formed,
            "label_confidence": confidence,
        }
        uncertainty = {
            "representation": "categorical_confidence",
            "confidence": confidence,
            "unknown_inputs": [
                key
                for key in ["dam_material_class", "buried_ice_presence"]
                if inputs[key] == "unknown"
            ],
        }
        return outputs, uncertainty, TOY_APPLICABILITY, warnings


def default_toy_modules() -> list[BaseProcessModule]:
    return [
        ToyP0TriggerModule(),
        ToyP1WaveGenerationModule(),
        ToyP2PropagationModule(),
        ToyP3OvertoppingModule(),
        ToyP4ErosionModule(),
    ]
