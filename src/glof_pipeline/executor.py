from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

import jsonschema

from .base import BaseProcessModule
from .provenance import git_commit, utc_now
from .physics_modules import (
    BroadCrestedWeirP3Module,
    ExcessShearErosionP4Module,
    HellerHagerP1Module,
    HellerHagerP2RadialPropagationModule,
)
from .serialization import content_hash, read_json, write_json
from .toy_modules import default_toy_modules
from .types import ModuleResult, PipelineContext, PipelineRunResult, STAGES, StageStatus


class PipelineConfigurationError(ValueError):
    pass


BLOCKING_STAGE_STATUSES = {
    StageStatus.FAILED,
    StageStatus.INSUFFICIENT_INPUT,
    StageStatus.OUT_OF_DOMAIN,
}


class PipelineExecutor:
    def __init__(
        self,
        modules: Iterable[BaseProcessModule],
        *,
        project_root: Path,
        schema_path: Path | None = None,
        fail_fast: bool = True,
    ) -> None:
        self.modules = list(modules)
        self.project_root = project_root.resolve()
        self.schema_path = schema_path or (
            self.project_root / "artifacts" / "s1" / "scenario_schema_v0.1.json"
        )
        self.fail_fast = fail_fast
        self._validate_module_chain()

    def _validate_module_chain(self) -> None:
        stages = [module.stage for module in self.modules]
        if stages != list(STAGES):
            raise PipelineConfigurationError(
                f"Module stages must be exactly {list(STAGES)}; received {stages}."
            )
        module_ids = [module.module_id for module in self.modules]
        if len(module_ids) != len(set(module_ids)):
            raise PipelineConfigurationError("module_id values must be unique.")

    def validate_scenario(self, scenario: dict[str, Any]) -> None:
        schema = read_json(self.schema_path)
        validator = jsonschema.Draft202012Validator(
            schema,
            format_checker=jsonschema.FormatChecker(),
        )
        errors = sorted(validator.iter_errors(scenario), key=lambda item: list(item.path))
        if errors:
            rendered = "; ".join(
                f"/{'/'.join(map(str, error.path))}: {error.message}" for error in errors
            )
            raise PipelineConfigurationError(f"Scenario validation failed: {rendered}")

    def run(
        self,
        scenario: dict[str, Any],
        *,
        output_root: Path,
        seed: int = 0,
    ) -> PipelineRunResult:
        self.validate_scenario(scenario)
        scenario_id = scenario["scenario_id"]
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        run_id = f"{timestamp}_{uuid.uuid4().hex[:8]}"
        run_dir = output_root.resolve() / scenario_id / run_id
        run_dir.mkdir(parents=True, exist_ok=False)
        code_version = git_commit(self.project_root)
        context = PipelineContext(
            scenario=scenario,
            scenario_id=scenario_id,
            run_id=run_id,
            run_dir=run_dir,
            seed=seed,
            code_version=code_version,
        )
        run_started_at = utc_now()
        write_json(run_dir / "scenario_input.json", scenario)

        failure_seen = False
        for module in self.modules:
            if failure_seen and self.fail_fast:
                result = self._skipped_result(module, context)
            else:
                result = module.execute(context)
            context.results[module.stage] = result
            write_json(run_dir / "stages" / f"{module.stage}.json", result.to_dict())
            if result.status in BLOCKING_STAGE_STATUSES:
                failure_seen = True

        physical_timeline = self._build_physical_timeline(context)
        write_json(run_dir / "snapshots" / "process_timeline.json", physical_timeline)

        run_status = "succeeded" if not failure_seen else "failed"
        non_applicable_stages = [
            stage
            for stage, result in context.results.items()
            if result.status is StageStatus.NOT_APPLICABLE
        ]
        module_label_semantics = {
            stage: result.provenance.get("label_semantics", "unknown")
            for stage, result in context.results.items()
        }
        manifest = {
            "schema_version": "0.1",
            "scenario_id": scenario_id,
            "run_id": run_id,
            "status": run_status,
            "completion_semantics": (
                "completed_with_non_applicable_stages"
                if non_applicable_stages and not failure_seen
                else "all_stages_succeeded"
                if not failure_seen
                else "blocked_by_stage_failure"
            ),
            "non_applicable_stages": non_applicable_stages,
            "seed": seed,
            "started_at": run_started_at,
            "completed_at": utc_now(),
            "code_version": code_version,
            "scenario_hash_sha256": content_hash(scenario),
            "stage_order": list(STAGES),
            "stages": [
                {
                    "stage": stage,
                    "module_id": result.module_id,
                    "module_version": result.module_version,
                    "status": result.status.value,
                    "result_uri": f"stages/{stage}.json",
                    "input_hash_sha256": result.provenance.get("input_hash_sha256"),
                }
                for stage, result in context.results.items()
            ],
            "artifacts": {
                "scenario_input": "scenario_input.json",
                "physical_timeline": "snapshots/process_timeline.json",
            },
            "label_semantics": self._pipeline_label_semantics(context),
            "module_label_semantics": module_label_semantics,
        }
        write_json(run_dir / "run_manifest.json", manifest)
        return PipelineRunResult(
            scenario_id=scenario_id,
            run_id=run_id,
            status=run_status,
            run_dir=run_dir,
            stage_results=context.results,
            manifest=manifest,
        )

    @staticmethod
    def _skipped_result(
        module: BaseProcessModule,
        context: PipelineContext,
    ) -> ModuleResult:
        now = utc_now()
        return ModuleResult(
            stage=module.stage,
            module_id=module.module_id,
            module_version=module.module_version,
            status=StageStatus.NOT_APPLICABLE,
            uncertainty={"status": "not_evaluated"},
            applicability={"status": "not_applicable", "reason": "upstream_failure"},
            provenance={
                "code_version": context.code_version,
                "scenario_id": context.scenario_id,
                "run_id": context.run_id,
                "seed": context.seed,
                "label_semantics": "not_evaluated_due_to_upstream_failure",
            },
            warnings=["Module was not executed because an upstream stage failed."],
            started_at=now,
            completed_at=now,
            runtime_ms=0.0,
        )

    @staticmethod
    def _build_physical_timeline(context: PipelineContext) -> dict[str, Any]:
        level_series = context.output("P2", "dam_front_water_level_ts", [])
        velocity_series = context.output("P2", "dam_front_velocity_ts", [])
        discharge_series = context.output("P3", "overtopping_discharge_ts", [])
        if not level_series:
            return {
                "schema_version": "0.1",
                "time_unit": "s",
                "snapshots": [],
                "status": "not_available",
            }
        velocity_by_time = {point["time_s"]: point for point in velocity_series}
        discharge_by_time = {point["time_s"]: point for point in discharge_series}
        snapshots = []
        for level in level_series:
            time_s = level["time_s"]
            velocity = velocity_by_time.get(time_s, {})
            discharge = discharge_by_time.get(time_s, {})
            snapshots.append(
                {
                    "time_s": time_s,
                    "P2": {
                        "water_level_elevation_m": level.get("water_level_elevation_m"),
                        "level_increment_m": level.get("level_increment_m"),
                        "velocity_m_s": velocity.get("velocity_m_s"),
                    },
                    "P3": {
                        "overtopping_depth_m": discharge.get("overtopping_depth_m", 0.0),
                        "discharge_m3_s": discharge.get("discharge_m3_s", 0.0),
                    },
                    "process_state": PipelineExecutor._state_at_time(context, time_s),
                }
            )
        return {
            "schema_version": "0.1",
            "scenario_id": context.scenario_id,
            "run_id": context.run_id,
            "time_origin": "trigger_start",
            "time_unit": "s",
            "coordinate_reference_system": context.scenario["environment"]["crs"],
            "snapshots": snapshots,
            "provenance": {
                "source_stages": ["P2", "P3"],
                "code_version": context.code_version,
            },
            "label_semantics": PipelineExecutor._pipeline_label_semantics(context),
        }

    @staticmethod
    def _pipeline_label_semantics(context: PipelineContext) -> str:
        semantics = {
            result.provenance.get("label_semantics", "unknown")
            for result in context.results.values()
        }
        if len(semantics) == 1:
            return next(iter(semantics))
        return "mixed_fidelity_pipeline_not_validated_hazard_truth"

    @staticmethod
    def _state_at_time(context: PipelineContext, time_s: float) -> str:
        arrival = float(context.output("P2", "dam_front_arrival_time_s", float("inf")))
        if time_s < arrival:
            return "wave_propagation"
        overtopping_series = context.output("P3", "overtopping_discharge_ts", [])
        active_times = [
            point["time_s"]
            for point in overtopping_series
            if point.get("discharge_m3_s", 0.0) > 0.0
        ]
        if active_times and min(active_times) <= time_s <= max(active_times):
            return "overtopping"
        return "dam_front_response"


def build_toy_pipeline(project_root: Path | None = None) -> PipelineExecutor:
    root = (project_root or Path.cwd()).resolve()
    return PipelineExecutor(default_toy_modules(), project_root=root)


def build_hybrid_p3_pipeline(
    *,
    effective_weir_length_m: float,
    weir_coefficient_si: float = 1.45,
    include_velocity_head: bool = True,
    project_root: Path | None = None,
) -> PipelineExecutor:
    """Build the S3-P3 mixed-fidelity chain (toy P0/P1/P2/P4 + physical P3)."""

    root = (project_root or Path.cwd()).resolve()
    modules = default_toy_modules()
    modules[3] = BroadCrestedWeirP3Module(
        effective_weir_length_m=effective_weir_length_m,
        weir_coefficient_si=weir_coefficient_si,
        include_velocity_head=include_velocity_head,
    )
    return PipelineExecutor(modules, project_root=root)


def build_hybrid_p1_p3_pipeline(
    *,
    effective_weir_length_m: float,
    weir_coefficient_si: float = 1.45,
    include_velocity_head: bool = True,
    project_root: Path | None = None,
) -> PipelineExecutor:
    """Build the S3 chain with physical P1/P3 and toy P0/P2/P4."""

    root = (project_root or Path.cwd()).resolve()
    modules = default_toy_modules()
    modules[1] = HellerHagerP1Module()
    modules[3] = BroadCrestedWeirP3Module(
        effective_weir_length_m=effective_weir_length_m,
        weir_coefficient_si=weir_coefficient_si,
        include_velocity_head=include_velocity_head,
    )
    return PipelineExecutor(modules, project_root=root)


def build_hybrid_p1_p2_p3_pipeline(
    *,
    effective_weir_length_m: float,
    weir_coefficient_si: float = 1.45,
    include_velocity_head: bool = True,
    project_root: Path | None = None,
) -> PipelineExecutor:
    """Build the S3 chain with physical P1/P2/P3 and toy P0/P4."""

    root = (project_root or Path.cwd()).resolve()
    modules = default_toy_modules()
    modules[1] = HellerHagerP1Module()
    modules[2] = HellerHagerP2RadialPropagationModule()
    modules[3] = BroadCrestedWeirP3Module(
        effective_weir_length_m=effective_weir_length_m,
        weir_coefficient_si=weir_coefficient_si,
        include_velocity_head=include_velocity_head,
    )
    return PipelineExecutor(modules, project_root=root)


def build_hybrid_p1_p2_p3_p4_pipeline(
    *,
    effective_weir_length_m: float,
    weir_coefficient_si: float = 1.45,
    include_velocity_head: bool = True,
    project_root: Path | None = None,
) -> PipelineExecutor:
    """Build the low-cost P0 boundary plus physical P1-P4 adapter chain."""

    root = (project_root or Path.cwd()).resolve()
    modules = default_toy_modules()
    modules[1] = HellerHagerP1Module()
    modules[2] = HellerHagerP2RadialPropagationModule()
    modules[3] = BroadCrestedWeirP3Module(
        effective_weir_length_m=effective_weir_length_m,
        weir_coefficient_si=weir_coefficient_si,
        include_velocity_head=include_velocity_head,
    )
    modules[4] = ExcessShearErosionP4Module()
    return PipelineExecutor(modules, project_root=root)
