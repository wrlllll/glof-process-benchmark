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
VAW_204_REFERENCE = (
    "https://ethz.ch/content/dam/ethz/special-interest/baug/vaw/vaw-dam/"
    "documents/das-institut/mitteilungen/2000-2009/204.pdf"
)
HELLER_SPINNEKEN_2015_REFERENCE = (
    "https://doi.org/10.1016/j.coastaleng.2015.06.006"
)
ZHOU_2026_MORAINE_EROSION_REFERENCE = (
    "https://doi.org/10.1007/s12665-026-12951-z"
)
CHANG_ZHANG_2010_REFERENCE = "https://doi.org/10.5194/nhess-10-933-2010"
BALMFORTH_2008_REFERENCE = "https://doi.org/10.1029/2007JF000756"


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


class HellerHagerP2RadialPropagationModule(BaseProcessModule):
    """Propagate a P1 near-field wave to the dam with a 3D decay relation.

    The scalar dam-front wave follows VAW 211 Eqs. (3.13)--(3.15). A
    first-order solitary-wave profile supplies an explicit, replaceable time
    series closure for P3; it is not a bathymetry-resolving simulation.
    """

    stage = "P2"
    module_id = "P2_HELLER_HAGER_3D_RADIAL_V0_1"
    label_semantics = "reduced_order_propagation_with_parametric_waveform_not_hazard_truth"
    evidence = [
        {
            "source_id": "VAW_211",
            "source_type": "official_technical_monograph",
            "uri": VAW_211_REFERENCE,
            "supports": "3D radial decay, period, amplitude, celerity, and domain",
        },
        {
            "source_id": "VAW_204",
            "source_type": "doctoral_monograph",
            "uri": VAW_204_REFERENCE,
            "supports": "First-order solitary-wave sech-squared profile",
        },
        {
            "source_id": "HELLER_SPINNEKEN_2015",
            "source_type": "peer_reviewed_primary_study",
            "uri": HELLER_SPINNEKEN_2015_REFERENCE,
            "supports": "Water-body geometry controls 2D and 3D wave decay",
        },
        {
            "source_id": "MCKINNEY2018",
            "source_type": "peer_reviewed_primary_counterevidence",
            "uri": MCKINNEY_2018_REFERENCE,
            "supports": "Bathymetry, topography, and 3D effects at Lake Palcacocha",
        },
    ]

    GRAVITY_M_S2 = 9.81
    RADIAL_DISTANCE_DOMAIN = (5.0, 30.0)
    PROPAGATION_ANGLE_DOMAIN = (-90.0, 90.0)
    SOLITARY_BREAKING_LIMIT = 0.78

    @classmethod
    def radial_wave_amplitude_m(
        cls,
        *,
        impulse_product_parameter: float,
        water_depth_m: float,
        radial_distance_m: float,
        propagation_angle_deg: float,
    ) -> float:
        """Return the scalar amplitude from the adapter's radial decay law.

        Keeping this relation as a small public kernel lets an external
        experiment supply a measured near-field boundary without inventing
        the slide variables needed by the full P1-P2 chain.
        """

        relative_distance = radial_distance_m / water_depth_m
        angle_factor = math.cos(
            math.radians((2.0 / 3.0) * propagation_angle_deg)
        ) ** 2
        relative_wave_height = (
            (3.0 / 2.0)
            * impulse_product_parameter ** (4.0 / 5.0)
            * angle_factor
            * relative_distance ** (-2.0 / 3.0)
        )
        return (4.0 / 5.0) * relative_wave_height * water_depth_m

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        lake = context.scenario["environment"]["lake"]
        dam = context.scenario["environment"]["dam"]
        trigger = context.scenario["trigger"]
        return {
            "impulse_product_parameter": float(
                context.require_output("P1", "impulse_product_parameter")
            ),
            "near_field_amplitude_m": float(
                context.require_output("P1", "initial_wave_amplitude_m")
            ),
            "maximum_wave_location_from_impact_m": float(
                context.require_output(
                    "P1", "maximum_wave_location_from_impact_m"
                )
            ),
            "slide_froude_number": float(
                context.require_output("P1", "slide_froude_number")
            ),
            "relative_slide_thickness": float(
                context.require_output("P1", "relative_slide_thickness")
            ),
            "relative_slide_mass": float(
                context.require_output("P1", "relative_slide_mass")
            ),
            "entry_angle_deg": float(trigger["entry_angle_deg"]),
            "impact_water_depth_m": float(lake["impact_water_depth_m"]),
            "lake_surface_elevation_m": float(lake["surface_elevation_m"]),
            "impact_to_dam_distance_m": float(dam["impact_to_dam_distance_m"]),
            "wave_propagation_angle_deg": float(
                dam["wave_propagation_angle_deg"]
            ),
        }

    @staticmethod
    def _positive_finite(value: Any, name: str) -> float:
        rendered = float(value)
        if not math.isfinite(rendered) or rendered <= 0.0:
            raise ModuleExecutionError(f"{name} must be finite and positive.")
        return rendered

    @staticmethod
    def _finite(value: Any, name: str) -> float:
        rendered = float(value)
        if not math.isfinite(rendered):
            raise ModuleExecutionError(f"{name} must be finite.")
        return rendered

    @staticmethod
    def _wave_type_matches(
        froude: float,
        relative_thickness: float,
        relative_mass: float,
        entry_angle_deg: float,
    ) -> tuple[str, float, float, float, list[str]]:
        product = (
            relative_thickness ** (1.0 / 3.0)
            * relative_mass
            * math.cos(math.radians((6.0 / 7.0) * entry_angle_deg))
        )
        stokes_boundary = (4.0 / 5.0) * froude ** (-7.0 / 5.0)
        bore_boundary = froude ** (-5.0 / 2.0)
        matches: list[str] = []
        if product < stokes_boundary:
            matches.append("stokes_like")
        if stokes_boundary <= product <= bore_boundary:
            matches.append("cnoidal_or_solitary_like")
        if product > bore_boundary:
            matches.append("bore_like")
        classification = matches[0] if len(matches) == 1 else "ambiguous"
        return classification, product, stokes_boundary, bore_boundary, matches

    def run_model(self, inputs, context):
        impulse = self._positive_finite(
            inputs["impulse_product_parameter"], "impulse_product_parameter"
        )
        near_amplitude = self._positive_finite(
            inputs["near_field_amplitude_m"], "near_field_amplitude_m"
        )
        max_location = self._positive_finite(
            inputs["maximum_wave_location_from_impact_m"],
            "maximum_wave_location_from_impact_m",
        )
        froude = self._positive_finite(
            inputs["slide_froude_number"], "slide_froude_number"
        )
        relative_thickness = self._positive_finite(
            inputs["relative_slide_thickness"], "relative_slide_thickness"
        )
        relative_mass = self._positive_finite(
            inputs["relative_slide_mass"], "relative_slide_mass"
        )
        depth = self._positive_finite(
            inputs["impact_water_depth_m"], "impact_water_depth_m"
        )
        distance = self._positive_finite(
            inputs["impact_to_dam_distance_m"], "impact_to_dam_distance_m"
        )
        surface_elevation = self._finite(
            inputs["lake_surface_elevation_m"], "lake_surface_elevation_m"
        )
        propagation_angle = self._finite(
            inputs["wave_propagation_angle_deg"], "wave_propagation_angle_deg"
        )
        entry_angle = self._finite(inputs["entry_angle_deg"], "entry_angle_deg")

        relative_distance = distance / depth
        relative_max_location = max_location / depth
        angle_factor = math.cos(math.radians((2.0 / 3.0) * propagation_angle)) ** 2
        relative_wave_height = (
            (3.0 / 2.0)
            * impulse ** (4.0 / 5.0)
            * angle_factor
            * relative_distance ** (-2.0 / 3.0)
        )
        wave_height = relative_wave_height * depth
        amplitude = self.radial_wave_amplitude_m(
            impulse_product_parameter=impulse,
            water_depth_m=depth,
            radial_distance_m=distance,
            propagation_angle_deg=propagation_angle,
        )
        period = (
            15.0
            * relative_wave_height ** (1.0 / 4.0)
            * math.sqrt(depth / self.GRAVITY_M_S2)
        )
        local_celerity = math.sqrt(self.GRAVITY_M_S2 * (depth + amplitude))
        mean_amplitude = 0.5 * (near_amplitude + amplitude)
        mean_path_celerity = math.sqrt(
            self.GRAVITY_M_S2 * (depth + mean_amplitude)
        )
        arrival_time = distance / mean_path_celerity
        characteristic_wavelength = period * local_celerity
        relative_amplitude = amplitude / depth

        (
            wave_type,
            wave_type_product,
            stokes_boundary,
            bore_boundary,
            wave_type_matches,
        ) = self._wave_type_matches(
            froude,
            relative_thickness,
            relative_mass,
            entry_angle,
        )

        lower_distance, upper_distance = self.RADIAL_DISTANCE_DOMAIN
        lower_angle, upper_angle = self.PROPAGATION_ANGLE_DOMAIN
        domain_checks = {
            "relative_radial_distance": {
                "value": round(relative_distance, 9),
                "minimum": lower_distance,
                "maximum": upper_distance,
                "in_domain": lower_distance <= relative_distance <= upper_distance,
            },
            "wave_propagation_angle_deg": {
                "value": propagation_angle,
                "minimum": lower_angle,
                "maximum": upper_angle,
                "in_domain": lower_angle <= propagation_angle <= upper_angle,
            },
            "beyond_near_field_maximum": {
                "value": round(relative_distance, 9),
                "minimum_exclusive": round(relative_max_location, 9),
                "in_domain": relative_distance > relative_max_location,
            },
            "nonbreaking_solitary_closure": {
                "value": round(relative_amplitude, 9),
                "maximum": self.SOLITARY_BREAKING_LIMIT,
                "in_domain": relative_amplitude <= self.SOLITARY_BREAKING_LIMIT,
            },
            "wave_type_classification_unambiguous": {
                "value": len(wave_type_matches),
                "expected": 1,
                "in_domain": len(wave_type_matches) == 1,
            },
        }
        all_in_domain = all(check["in_domain"] for check in domain_checks.values())

        wave_number = math.sqrt(3.0 * amplitude / (4.0 * depth**3))
        pulse_scale_s = 1.0 / (wave_number * local_celerity)
        time_step = max(0.1, min(1.0, period / 40.0))
        end_time = arrival_time + max(3.0 * period, 8.0 * pulse_scale_s)
        sample_count = int(math.ceil(end_time / time_step))
        time_values = {
            round(index * time_step, 9) for index in range(sample_count + 1)
        }
        time_values.add(round(arrival_time, 9))
        level_series: list[dict[str, float]] = []
        velocity_series: list[dict[str, float]] = []
        for time_s in sorted(time_values):
            argument = wave_number * local_celerity * (time_s - arrival_time)
            increment = 0.0 if abs(argument) > 12.0 else amplitude / math.cosh(argument) ** 2
            if increment < 5e-7:
                increment = 0.0
            velocity = local_celerity * increment / (depth + increment)
            level_series.append(
                {
                    "time_s": round(time_s, 6),
                    "level_increment_m": round(increment, 6),
                    "water_level_elevation_m": round(
                        surface_elevation + increment, 6
                    ),
                }
            )
            velocity_series.append(
                {
                    "time_s": round(time_s, 6),
                    "velocity_m_s": round(velocity, 6),
                }
            )

        outputs = {
            "dam_front_response": "wave_reached",
            "propagation_method": "vaw_211_three_dimensional_radial_decay",
            "impact_to_dam_distance_m": round(distance, 6),
            "wave_propagation_angle_deg": round(propagation_angle, 6),
            "relative_radial_distance": round(relative_distance, 9),
            "dam_front_wave_height_m": round(wave_height, 6),
            "dam_front_wave_amplitude_m": round(amplitude, 6),
            "dam_front_max_level_increment_m": round(amplitude, 6),
            "dam_front_wave_period_s": round(period, 6),
            "dam_front_wave_celerity_m_s": round(local_celerity, 6),
            "dam_front_mean_path_celerity_m_s": round(mean_path_celerity, 6),
            "dam_front_arrival_time_s": round(arrival_time, 6),
            "dam_front_characteristic_wavelength_m": round(
                characteristic_wavelength, 6
            ),
            "initial_wave_type_classification": wave_type,
            "wave_type_product": round(wave_type_product, 9),
            "wave_type_stokes_boundary": round(stokes_boundary, 9),
            "wave_type_bore_boundary": round(bore_boundary, 9),
            "waveform_closure": "first_order_solitary_sech_squared",
            "dam_front_water_level_ts": level_series,
            "dam_front_velocity_ts": velocity_series,
        }
        uncertainty = {
            "representation": "structural_and_input",
            "quantified_prediction_interval": False,
            "scalar_wave_source": "VAW_211_equations_3_13_to_3_15",
            "time_series_closure": "VAW_204_first_order_solitary_wave_profile",
            "dominant_structural_assumptions": [
                "free_radial_three_dimensional_spreading",
                "constant_representative_water_depth",
                "straight_impact_to_dam_path",
                "no_reflection_refraction_or_shoaling",
                "solitary_wave_closure_for_dam_front_time_series",
            ],
        }
        applicability = {
            "status": "in_domain" if all_in_domain else "out_of_domain",
            "intended_use": "screening_scenario_generation_and_p3_boundary",
            "domain_checks": domain_checks,
            "not_validated_for": [
                "variable_bathymetry",
                "shoreline_reflection_and_interference",
                "dam_face_runup",
                "wave_breaking_and_bore_front",
                "site_calibrated_hazard_prediction",
            ],
        }
        warnings = [
            "P2 uses idealized free radial spreading and does not resolve lake bathymetry.",
            "The VAW 211 2D-to-3D transformation is theoretically derived and lacks direct validation in the manual.",
            "The sech-squared time series is a solitary-wave closure, not a simulated free-surface record.",
            "Reflections, refraction, shoaling, run-up, and multi-wave interference are omitted.",
            "The wave-type classification is based on 2D tests because a reliable 3D classification is unavailable.",
        ]
        if not all_in_domain:
            failed = [
                name for name, check in domain_checks.items() if not check["in_domain"]
            ]
            warnings.append("Out-of-domain P2 conditions: " + ", ".join(failed))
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

    @staticmethod
    def discharge_from_energy_head_m3_s(
        *,
        energy_head_m: float,
        effective_weir_length_m: float,
        weir_coefficient_si: float,
    ) -> float:
        """Evaluate the adapter's quasi-steady broad-crested rating kernel."""

        return (
            weir_coefficient_si
            * effective_weir_length_m
            * max(0.0, energy_head_m) ** 1.5
        )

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
            discharge = self.discharge_from_energy_head_m3_s(
                energy_head_m=head,
                effective_weir_length_m=length,
                weir_coefficient_si=coefficient,
            )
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


class ExcessShearErosionP4Module(BaseProcessModule):
    """Screen cumulative crest erosion without asserting deterministic breach.

    The adapter follows the excess-shear erosion law used by Zhou et al. (2026)
    for surge-wave overtopping of non-ice-cored moraine dams.  It brackets
    structural feedback with a fixed-crest lower path and a one-way
    crest-lowering upper path.  Crossing the freeboard threshold indicates
    possible hydraulic instability, not a simulated final breach.
    """

    stage = "P4"
    module_id = "P4_EXCESS_SHEAR_EROSION_SCREEN_V0_1"
    label_semantics = "erosion_depth_interval_and_instability_screen_not_breach_truth"
    evidence = [
        {
            "source_id": "ZHOU2026_MORAINE_EROSION",
            "source_type": "peer_reviewed_primary_flume_study",
            "uri": ZHOU_2026_MORAINE_EROSION_REFERENCE,
            "supports": "Excess-shear erosion law, surge-wave velocity relation, and cumulative failure threshold",
        },
        {
            "source_id": "CHANG_ZHANG2010",
            "source_type": "peer_reviewed_primary_model_and_field_study",
            "uri": CHANG_ZHANG_2010_REFERENCE,
            "supports": "Material-based erodibility and critical-shear relations with units",
        },
        {
            "source_id": "BALMFORTH2008",
            "source_type": "peer_reviewed_primary_counterevidence",
            "uri": BALMFORTH_2008_REFERENCE,
            "supports": "A single overtopping wave generally does not establish moraine-dam breach",
        },
    ]

    GRAVITY_M_S2 = 9.81
    FIELD_MANNING_DENOMINATOR = 12.0
    SURGE_VELOCITY_FACTOR = 2.23
    MM3_PER_M2_TO_M = 1.0e-9

    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        dam = context.scenario["environment"]["dam"]
        lake = context.scenario["environment"]["lake"]
        return {
            "overtopping_state": context.require_output("P3", "overtopping_state"),
            "overtopping_discharge_ts": context.require_output(
                "P3", "overtopping_discharge_ts"
            ),
            "dam_crest_elevation_m": dam["crest_elevation_m"],
            "dam_freeboard_m": dam["freeboard_m"],
            "dam_material_class": dam.get("material_class"),
            "buried_ice_presence": dam.get("buried_ice_presence", "unknown"),
            "grain_size_d50_m": dam.get("grain_size_d50_m"),
            "saturated_density_kg_m3": dam.get("saturated_density_kg_m3"),
            "internal_friction_angle_deg": dam.get(
                "internal_friction_angle_deg"
            ),
            "void_ratio": dam.get("void_ratio"),
            "uniformity_coefficient": dam.get("uniformity_coefficient"),
            "material_source_type": dam.get("material_source_type", "unknown"),
            "material_source_id": dam.get("material_source_id"),
            "water_density_kg_m3": lake.get("water_density_kg_m3", 1000.0),
        }

    @staticmethod
    def _finite(value: Any, name: str) -> float:
        if value is None:
            raise ModuleExecutionError(f"Missing required P4 material input: {name}.")
        rendered = float(value)
        if not math.isfinite(rendered):
            raise ModuleExecutionError(f"{name} must be finite.")
        return rendered

    @classmethod
    def _hydraulic_response(
        cls,
        depth_m: float,
        *,
        water_density_kg_m3: float,
        manning_n: float,
        critical_shear_stress_pa: float,
        erodibility_coefficient_mm3_n_s: float,
    ) -> tuple[float, float, float]:
        if depth_m <= 0.0:
            return 0.0, 0.0, 0.0
        velocity = cls.SURGE_VELOCITY_FACTOR * math.sqrt(
            cls.GRAVITY_M_S2 * depth_m
        )
        shear_stress = (
            water_density_kg_m3
            * cls.GRAVITY_M_S2
            * manning_n**2
            * velocity**2
            / depth_m ** (1.0 / 3.0)
        )
        excess_shear = max(0.0, shear_stress - critical_shear_stress_pa)
        erosion_rate = (
            erodibility_coefficient_mm3_n_s
            * excess_shear
            * cls.MM3_PER_M2_TO_M
        )
        return shear_stress, excess_shear, erosion_rate

    def _no_overtopping_result(self):
        outputs = {
            "erosion_state": "none",
            "erosion_response_level": "no_hydraulic_loading",
            "erosion_depth_interval_m": [0.0, 0.0],
            "maximum_bed_shear_stress_interval_pa": [0.0, 0.0],
            "failure_threshold_status": "not_reached",
            "failure_threshold_depth_m": 0.0,
            "breach_formed": False,
            "erosion_probability": None,
            "erosion_response_ts": [],
            "label_confidence": "conditional",
        }
        uncertainty = {
            "representation": "structural_interval",
            "probability_estimated": False,
            "reason": "No overtopping hydraulic load in the supplied P3 event.",
        }
        applicability = {
            "status": "not_applicable",
            "reason": "No overtopping occurred; material erosion parameters were not needed.",
        }
        warnings = [
            "No overtopping erosion was evaluated because the P3 event contained no overtopping."
        ]
        return outputs, uncertainty, applicability, warnings

    def run_model(self, inputs, context):
        if inputs["overtopping_state"] == "no_overtopping":
            return self._no_overtopping_result()

        series = inputs["overtopping_discharge_ts"]
        if not isinstance(series, list) or len(series) < 2:
            raise ModuleExecutionError(
                "overtopping_discharge_ts must contain at least two samples."
            )

        crest = self._finite(
            inputs["dam_crest_elevation_m"], "dam_crest_elevation_m"
        )
        freeboard = self._finite(inputs["dam_freeboard_m"], "dam_freeboard_m")
        d50 = self._finite(inputs["grain_size_d50_m"], "grain_size_d50_m")
        soil_density = self._finite(
            inputs["saturated_density_kg_m3"], "saturated_density_kg_m3"
        )
        friction_angle = self._finite(
            inputs["internal_friction_angle_deg"],
            "internal_friction_angle_deg",
        )
        void_ratio = self._finite(inputs["void_ratio"], "void_ratio")
        uniformity = self._finite(
            inputs["uniformity_coefficient"], "uniformity_coefficient"
        )
        water_density = self._finite(
            inputs["water_density_kg_m3"], "water_density_kg_m3"
        )

        if freeboard < 0.0:
            raise ModuleExecutionError("dam_freeboard_m cannot be negative.")
        for name, value in {
            "grain_size_d50_m": d50,
            "saturated_density_kg_m3": soil_density,
            "void_ratio": void_ratio,
            "uniformity_coefficient": uniformity,
            "water_density_kg_m3": water_density,
        }.items():
            if value <= 0.0:
                raise ModuleExecutionError(f"{name} must be positive.")
        if not 0.0 < friction_angle < 90.0:
            raise ModuleExecutionError(
                "internal_friction_angle_deg must be between 0 and 90."
            )

        domain_checks = {
            "noncohesive_material": {
                "value": inputs["dam_material_class"],
                "expected": "noncohesive",
                "in_domain": inputs["dam_material_class"] == "noncohesive",
            },
            "no_buried_ice": {
                "value": inputs["buried_ice_presence"],
                "expected": "absent",
                "in_domain": inputs["buried_ice_presence"] == "absent",
            },
            "soil_denser_than_water": {
                "value": soil_density,
                "minimum_exclusive": water_density,
                "in_domain": soil_density > water_density,
            },
            "uniformity_coefficient": {
                "value": uniformity,
                "minimum": 1.0,
                "in_domain": uniformity >= 1.0,
            },
        }
        all_in_domain = all(check["in_domain"] for check in domain_checks.values())
        if not all_in_domain:
            failed = [
                name for name, check in domain_checks.items() if not check["in_domain"]
            ]
            outputs = {
                "erosion_state": "not_evaluated",
                "erosion_response_level": "outside_model_domain",
                "erosion_depth_interval_m": None,
                "failure_threshold_status": "not_evaluated",
                "breach_formed": None,
                "erosion_probability": None,
                "label_confidence": "insufficient",
            }
            uncertainty = {
                "representation": "not_evaluated",
                "probability_estimated": False,
                "unknown_or_unsupported_mechanisms": failed,
            }
            applicability = {
                "status": "out_of_domain",
                "domain_checks": domain_checks,
                "not_validated_for": [
                    "cohesive_material",
                    "ice_cored_moraine",
                    "soil_density_not_exceeding_water_density",
                ],
            }
            warnings = [
                "P4 was not evaluated outside its noncohesive, non-ice-cored material domain.",
                "Out-of-domain P4 conditions: " + ", ".join(failed),
            ]
            return outputs, uncertainty, applicability, warnings

        manning_n = d50 ** (1.0 / 6.0) / self.FIELD_MANNING_DENOMINATOR
        critical_shear = (
            (2.0 / 3.0)
            * self.GRAVITY_M_S2
            * d50
            * (soil_density - water_density)
            * math.tan(math.radians(friction_angle))
        )
        erodibility = 20075.0 * void_ratio**4.77 * uniformity ** (-0.76)

        normalized: list[dict[str, float]] = []
        previous_time: float | None = None
        for point in series:
            time_s = self._finite(point.get("time_s"), "overtopping time_s")
            if previous_time is not None and time_s <= previous_time:
                raise ModuleExecutionError(
                    "overtopping_discharge_ts time_s values must be strictly increasing."
                )
            previous_time = time_s
            water_level = self._finite(
                point.get("water_level_elevation_m"),
                "water_level_elevation_m",
            )
            normalized.append(
                {
                    "time_s": time_s,
                    "signed_overtopping_depth_m": water_level - crest,
                }
            )

        lower_depth = 0.0
        upper_depth = 0.0
        effective_erosion_duration = 0.0
        response_series: list[dict[str, float]] = []
        maximum_lower_shear = 0.0
        maximum_upper_shear = 0.0

        def response(depth: float) -> tuple[float, float, float]:
            return self._hydraulic_response(
                depth,
                water_density_kg_m3=water_density,
                manning_n=manning_n,
                critical_shear_stress_pa=critical_shear,
                erodibility_coefficient_mm3_n_s=erodibility,
            )

        first_signed = normalized[0]["signed_overtopping_depth_m"]
        first_lower = response(max(0.0, first_signed))
        first_upper = response(max(0.0, first_signed + upper_depth))
        response_series.append(
            {
                "time_s": round(normalized[0]["time_s"], 6),
                "signed_overtopping_depth_m": round(first_signed, 9),
                "bed_shear_stress_lower_pa": round(first_lower[0], 6),
                "bed_shear_stress_upper_pa": round(first_upper[0], 6),
                "cumulative_erosion_lower_m": 0.0,
                "cumulative_erosion_upper_m": 0.0,
            }
        )

        for left, right in zip(normalized, normalized[1:]):
            delta_t = right["time_s"] - left["time_s"]
            left_lower = response(
                max(0.0, left["signed_overtopping_depth_m"])
            )
            right_lower = response(
                max(0.0, right["signed_overtopping_depth_m"])
            )
            lower_increment = 0.5 * delta_t * (left_lower[2] + right_lower[2])
            lower_depth += lower_increment

            left_upper_depth = max(
                0.0, left["signed_overtopping_depth_m"] + upper_depth
            )
            left_upper = response(left_upper_depth)
            predicted_upper_depth = upper_depth + left_upper[2] * delta_t
            right_upper_depth = max(
                0.0,
                right["signed_overtopping_depth_m"] + predicted_upper_depth,
            )
            right_upper = response(right_upper_depth)
            upper_increment = 0.5 * delta_t * (left_upper[2] + right_upper[2])
            upper_depth += upper_increment

            if left_upper[1] > 0.0 or right_upper[1] > 0.0:
                effective_erosion_duration += delta_t
            maximum_lower_shear = max(
                maximum_lower_shear, left_lower[0], right_lower[0]
            )
            maximum_upper_shear = max(
                maximum_upper_shear, left_upper[0], right_upper[0]
            )
            response_series.append(
                {
                    "time_s": round(right["time_s"], 6),
                    "signed_overtopping_depth_m": round(
                        right["signed_overtopping_depth_m"], 9
                    ),
                    "bed_shear_stress_lower_pa": round(right_lower[0], 6),
                    "bed_shear_stress_upper_pa": round(right_upper[0], 6),
                    "cumulative_erosion_lower_m": round(lower_depth, 12),
                    "cumulative_erosion_upper_m": round(upper_depth, 12),
                }
            )

        if lower_depth >= freeboard:
            threshold_status = "screening_threshold_exceeded"
        elif upper_depth >= freeboard:
            threshold_status = "bracketed_uncertain"
        else:
            threshold_status = "not_reached"

        if upper_depth <= 0.0:
            erosion_state = "none"
            response_level = "below_critical_shear"
        elif threshold_status == "not_reached":
            erosion_state = "local_erosion"
            response_level = "effective_erosion_below_instability_threshold"
        else:
            erosion_state = "sustained_erosion"
            response_level = "instability_threshold_reached_or_bracketed"

        outputs = {
            "erosion_state": erosion_state,
            "erosion_response_level": response_level,
            "erosion_depth_interval_m": [
                round(lower_depth, 9),
                round(upper_depth, 9),
            ],
            "maximum_bed_shear_stress_interval_pa": [
                round(maximum_lower_shear, 6),
                round(maximum_upper_shear, 6),
            ],
            "critical_shear_stress_pa": round(critical_shear, 6),
            "erodibility_coefficient_mm3_n_s": round(erodibility, 6),
            "manning_roughness_s_m_one_third": round(manning_n, 9),
            "effective_erosion_duration_s": round(
                effective_erosion_duration, 6
            ),
            "failure_threshold_status": threshold_status,
            "failure_threshold_depth_m": round(freeboard, 6),
            "breach_formed": None,
            "erosion_probability": None,
            "erosion_response_ts": response_series,
            "label_confidence": "low",
        }
        uncertainty = {
            "representation": "structural_interval",
            "probability_estimated": False,
            "lower_bound_semantics": "fixed_initial_crest_no_erosion_feedback",
            "upper_bound_semantics": "one_way_crest_lowering_feedback_without_breach_hydraulics",
            "material_source_type": inputs["material_source_type"],
            "material_source_id": inputs["material_source_id"],
            "dominant_unresolved_processes": [
                "reflected_multi_wave_loading",
                "lateral_gully_widening",
                "headcut_migration_and_slope_collapse",
                "lake_drawdown_and_breach_discharge_feedback",
                "depth_varying_material_erodibility",
            ],
        }
        applicability = {
            "status": "in_domain",
            "intended_use": "erosion_screening_and_benchmark_scenario_labels",
            "domain_checks": domain_checks,
            "conditions": [
                "noncohesive_moraine_material",
                "no_buried_ice",
                "surge_overtopping_depth_time_series_available",
                "field_scale_manning_denominator_12",
            ],
            "not_validated_for": [
                "cohesive_or_ice_cored_dams",
                "final_breach_geometry_or_outflow_hydrograph",
                "deterministic_breach_probability",
                "site_calibrated_hazard_prediction",
            ],
        }
        warnings = [
            "The erosion interval is a screening bracket, not a calibrated confidence interval.",
            "Breach formation is deliberately left null because lateral widening, headcut migration, and breach hydraulics are not simulated.",
            "The current P2 event omits reflected waves, although experiments show that repeated overtopping can control moraine-dam failure.",
            "Material relations transferred from landslide-dam and flume studies require site-specific verification.",
        ]
        return outputs, uncertainty, applicability, warnings

    def result_status(self, outputs, uncertainty, applicability):
        if applicability.get("status") == "out_of_domain":
            return StageStatus.OUT_OF_DOMAIN
        if applicability.get("status") == "not_applicable":
            return StageStatus.NOT_APPLICABLE
        return StageStatus.SUCCEEDED

