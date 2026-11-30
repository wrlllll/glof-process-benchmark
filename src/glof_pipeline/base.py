from __future__ import annotations

from abc import ABC, abstractmethod
from time import perf_counter
from typing import Any

from .provenance import utc_now
from .serialization import content_hash
from .types import ModuleResult, PipelineContext, STAGES, StageStatus


class ModuleExecutionError(RuntimeError):
    """Expected module failure that should be recorded in the run manifest."""


class BaseProcessModule(ABC):
    stage: str
    module_id: str
    module_version: str = "0.1"
    label_semantics: str = "toy_architecture_output_not_physical_truth"
    evidence: list[dict[str, str]] = []

    def __init__(self) -> None:
        if self.stage not in STAGES:
            raise ValueError(f"Unknown process stage: {self.stage}")

    @abstractmethod
    def collect_inputs(self, context: PipelineContext) -> dict[str, Any]:
        """Collect only the values actually consumed by this module."""

    @abstractmethod
    def run_model(
        self,
        inputs: dict[str, Any],
        context: PipelineContext,
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[str]]:
        """Return outputs, uncertainty, applicability, and warnings."""

    def result_status(
        self,
        outputs: dict[str, Any],
        uncertainty: dict[str, Any],
        applicability: dict[str, Any],
    ) -> StageStatus:
        """Allow adapters to distinguish domain failure from execution failure."""

        return StageStatus.SUCCEEDED

    def execute(self, context: PipelineContext) -> ModuleResult:
        started_at = utc_now()
        started_clock = perf_counter()
        inputs: dict[str, Any] = {}
        try:
            inputs = self.collect_inputs(context)
            outputs, uncertainty, applicability, warnings = self.run_model(inputs, context)
            status = self.result_status(outputs, uncertainty, applicability)
        except (KeyError, ValueError, ModuleExecutionError, RuntimeError) as exc:
            outputs = {}
            uncertainty = {"status": "not_evaluated"}
            applicability = {"status": "unknown"}
            warnings = [f"{type(exc).__name__}: {exc}"]
            status = StageStatus.FAILED
        completed_at = utc_now()
        runtime_ms = round((perf_counter() - started_clock) * 1000.0, 3)
        upstream = {
            stage: {
                "module_id": result.module_id,
                "module_version": result.module_version,
                "status": result.status.value,
            }
            for stage, result in context.results.items()
        }
        provenance = {
            "module_class": f"{type(self).__module__}.{type(self).__qualname__}",
            "code_version": context.code_version,
            "scenario_id": context.scenario_id,
            "run_id": context.run_id,
            "seed": context.seed,
            "input_hash_sha256": content_hash(inputs),
            "upstream_modules": upstream,
            "label_semantics": self.label_semantics,
            "evidence": self.evidence,
        }
        return ModuleResult(
            stage=self.stage,
            module_id=self.module_id,
            module_version=self.module_version,
            status=status,
            inputs_used=inputs,
            outputs=outputs,
            uncertainty=uncertainty,
            applicability=applicability,
            provenance=provenance,
            warnings=warnings,
            started_at=started_at,
            completed_at=completed_at,
            runtime_ms=runtime_ms,
        )
