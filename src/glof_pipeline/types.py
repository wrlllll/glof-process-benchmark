from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


STAGES = ("P0", "P1", "P2", "P3", "P4")


class StageStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    INSUFFICIENT_INPUT = "insufficient_input"
    OUT_OF_DOMAIN = "out_of_domain"
    NOT_APPLICABLE = "not_applicable"


@dataclass(slots=True)
class ModuleResult:
    stage: str
    module_id: str
    module_version: str
    status: StageStatus
    inputs_used: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    uncertainty: dict[str, Any] = field(default_factory=dict)
    applicability: dict[str, Any] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    started_at: str | None = None
    completed_at: str | None = None
    runtime_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data


@dataclass(slots=True)
class PipelineContext:
    scenario: dict[str, Any]
    scenario_id: str
    run_id: str
    run_dir: Path
    seed: int
    code_version: str
    results: dict[str, ModuleResult] = field(default_factory=dict)

    def output(self, stage: str, key: str, default: Any = None) -> Any:
        result = self.results.get(stage)
        if result is None:
            return default
        return result.outputs.get(key, default)

    def require_output(self, stage: str, key: str) -> Any:
        result = self.results.get(stage)
        if result is None:
            raise KeyError(f"Missing upstream stage result: {stage}")
        if result.status is not StageStatus.SUCCEEDED:
            raise RuntimeError(f"Upstream stage {stage} did not succeed: {result.status.value}")
        if key not in result.outputs:
            raise KeyError(f"Missing upstream output: {stage}.{key}")
        return result.outputs[key]


@dataclass(slots=True)
class PipelineRunResult:
    scenario_id: str
    run_id: str
    status: str
    run_dir: Path
    stage_results: dict[str, ModuleResult]
    manifest: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "run_id": self.run_id,
            "status": self.status,
            "run_dir": str(self.run_dir),
            "stage_results": {
                stage: result.to_dict() for stage, result in self.stage_results.items()
            },
            "manifest": self.manifest,
        }
