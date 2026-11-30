"""Executable GLOF process workflow research prototype."""

from .executor import (
    PipelineExecutor,
    build_hybrid_p1_p3_pipeline,
    build_hybrid_p3_pipeline,
    build_toy_pipeline,
)
from .physics_modules import BroadCrestedWeirP3Module, HellerHagerP1Module
from .types import ModuleResult, PipelineRunResult, StageStatus

__all__ = [
    "ModuleResult",
    "BroadCrestedWeirP3Module",
    "HellerHagerP1Module",
    "PipelineExecutor",
    "PipelineRunResult",
    "StageStatus",
    "build_hybrid_p1_p3_pipeline",
    "build_hybrid_p3_pipeline",
    "build_toy_pipeline",
]
