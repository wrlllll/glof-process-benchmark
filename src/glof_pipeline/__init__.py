"""Executable GLOF process workflow research prototype."""

from .executor import (
    PipelineExecutor,
    build_hybrid_p1_p2_p3_p4_pipeline,
    build_hybrid_p1_p2_p3_pipeline,
    build_hybrid_p1_p3_pipeline,
    build_hybrid_p3_pipeline,
    build_toy_pipeline,
)
from .counterfactual import (
    compare_lake_level_lowering_pair,
    create_lake_level_lowering_scenario,
    materialize_executed_scenario,
    run_lake_level_lowering_pair,
)
from .physics_modules import (
    BroadCrestedWeirP3Module,
    ExcessShearErosionP4Module,
    HellerHagerP1Module,
    HellerHagerP2RadialPropagationModule,
)
from .types import ModuleResult, PipelineRunResult, StageStatus
from .visualization import (
    VisualizationDataError,
    build_synchronized_frame_manifest,
    export_visualization_bundle,
    render_static_process_overview,
    write_interactive_process_viewer,
)
from .scenario_library import (
    assess_scenario_library_quality,
    create_volume_scaled_scenario,
    execute_scenario_design,
    export_scenario_library,
    find_critical_lowering,
    generate_scenario_design,
)

__all__ = [
    "ModuleResult",
    "BroadCrestedWeirP3Module",
    "ExcessShearErosionP4Module",
    "HellerHagerP1Module",
    "HellerHagerP2RadialPropagationModule",
    "PipelineExecutor",
    "PipelineRunResult",
    "StageStatus",
    "compare_lake_level_lowering_pair",
    "create_lake_level_lowering_scenario",
    "materialize_executed_scenario",
    "run_lake_level_lowering_pair",
    "VisualizationDataError",
    "build_synchronized_frame_manifest",
    "export_visualization_bundle",
    "render_static_process_overview",
    "write_interactive_process_viewer",
    "assess_scenario_library_quality",
    "create_volume_scaled_scenario",
    "execute_scenario_design",
    "export_scenario_library",
    "find_critical_lowering",
    "generate_scenario_design",
    "build_hybrid_p1_p2_p3_p4_pipeline",
    "build_hybrid_p1_p2_p3_pipeline",
    "build_hybrid_p1_p3_pipeline",
    "build_hybrid_p3_pipeline",
    "build_toy_pipeline",
]
