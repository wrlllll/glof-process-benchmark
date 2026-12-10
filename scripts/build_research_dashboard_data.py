from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = REPO_ROOT / "frontend" / "research-dashboard-snapshot.json"
APP_DATA_PATH = REPO_ROOT / "frontend" / "research-dashboard" / "src" / "data.json"
TRACKER_PATH = REPO_ROOT / "refine-logs" / "EXPERIMENT_TRACKER.md"
RUN_MAP_PATH = REPO_ROOT / "refine-logs" / "MAINLINE_RUN_MAP.json"
R033_PATH = REPO_ROOT / "benchmark" / "spatial_v0.2" / "ablation_results.json"
R034_PATH = REPO_ROOT / "benchmark" / "spatial_v0.2" / "raster_ablation_results.json"


MILESTONE_NAMES = {
    "M1": "P0—P4过程底座",
    "M2": "Benchmark测量有效性与构建",
    "M3": "模型评测、诊断与发布",
}

STATUS_LABELS = {
    "DONE": "已完成",
    "IN_PROGRESS": "进行中",
    "DEFERRED": "条件性延期",
    "PLANNED": "计划中",
    "CONDITIONAL": "条件性工作",
}


def read_tasks() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    run_map = json.loads(RUN_MAP_PATH.read_text(encoding="utf-8"))
    mapped_runs = {row["run_id"]: row for row in run_map["runs"]}
    if len(mapped_runs) != len(run_map["runs"]):
        raise ValueError("Duplicate run IDs in mainline run map")
    for line in TRACKER_PATH.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| R\d{3} \|", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 9:
            raise ValueError(f"Unexpected tracker row: {line}")
        run_id, milestone, purpose, system, data, criterion, priority, status, note = cells
        if status not in STATUS_LABELS:
            raise ValueError(f"Unknown tracker status: {status}")
        mapped = mapped_runs.get(run_id)
        if mapped is None or (milestone, status) != (
            mapped["milestone"], mapped["status"]
        ):
            raise ValueError(f"Tracker/run-map mismatch: {run_id}")
        rows.append(
            {
                "runId": run_id,
                "runNamespace": run_map["namespace"],
                "legacyRunIds": mapped["legacy_runs"],
                "runNumber": int(run_id[1:]),
                "milestone": milestone,
                "milestoneName": MILESTONE_NAMES[milestone],
                "purpose": purpose,
                "system": system,
                "data": data,
                "criterion": criterion,
                "priority": priority,
                "status": status,
                "statusLabel": STATUS_LABELS[status],
                "note": note,
            }
        )
    if len(rows) != len(mapped_runs) or {row["runId"] for row in rows} != set(mapped_runs):
        raise ValueError("Tracker has missing or duplicate mainline runs")
    return rows


def milestone_rows(tasks: list[dict[str, object]]) -> list[dict[str, object]]:
    output = []
    for milestone, name in MILESTONE_NAMES.items():
        selected = [row for row in tasks if row["milestone"] == milestone]
        if not selected:
            continue
        completed = sum(row["status"] == "DONE" for row in selected)
        in_progress = sum(row["status"] == "IN_PROGRESS" for row in selected)
        deferred = sum(row["status"] == "DEFERRED" for row in selected)
        status = (
            "DONE" if completed == len(selected)
            else "IN_PROGRESS" if in_progress
            else "PLANNED"
        )
        output.append(
            {
                "milestone": milestone,
                "name": name,
                "total": len(selected),
                "completed": completed,
                "inProgress": in_progress,
                "deferred": deferred,
                "planned": sum(row["status"] == "PLANNED" for row in selected),
                "conditional": sum(row["status"] == "CONDITIONAL" for row in selected),
                "completionRate": completed / len(selected),
                "status": status,
                "statusLabel": STATUS_LABELS[status],
                "runRange": ", ".join(row["runId"] for row in selected),
            }
        )
    return output


def ablation_rows(path: Path, audit: str) -> list[dict[str, object]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    labels = {
        "constant": "常数基线",
        "global_prefix": "全局前缀",
        "source_geometry": "源区几何",
        "spatial_engineered": "工程空间特征",
        "full_raster": "完整栅格",
        "no_bathymetry": "遮蔽地形",
        "no_dynamics": "遮蔽动态",
        "last_frame_only": "仅末帧",
    }
    return [
        {
            "audit": audit,
            "variant": variant,
            "label": labels[variant],
            "peakMaeM": metrics["far_field_peak_mae_m"],
            "arrivalMaeS": metrics["arrival_time_mae_s"],
            "transmissionF1": metrics["transmission_macro_f1"],
        }
        for variant, metrics in payload["test_summary"].items()
    ]


def artifact_rows() -> list[dict[str, str]]:
    definitions = [
        ("路线", "R000", "当前研究路线", "RESEARCH_ROUTE_CURRENT.md", "物理仿真、Benchmark与多模态研究的当前主线"),
        ("路线", "R000", "总体规划与进度", "PROJECT_ROADMAP.md", "mainline-v2 R001—R018有效证据、范围与停止条件"),
        ("路线", "R000", "旧资产与恢复条件", "archive/legacy_scope/LEGACY_ASSET_INDEX.md", "旧Run、复用价值、暂停原因和保留位置"),
        ("评测", "R024", "独立阶段评测", "artifacts/validation/R024_independent_stage_evaluation_v0.1.md", "P1—P4共355条外部案例"),
        ("求解器", "R026", "Bullard全41次冻结评测", "artifacts/solver/R026_locked_all41_evaluation_v0.2.md", "二维传播求解器的已知数据集全量评测"),
        ("求解器", "R029", "二阶地形SWE2D", "artifacts/solver/R029_second_order_topographic_swe2d_v0.4.md", "静水保持、质量门控和耗散比较"),
        ("数据", "R030", "时空场数据契约", "artifacts/solver/R030_spatiotemporal_field_bundle_v0.1.md", "context、trajectory与targets分包"),
        ("Benchmark", "R031", "空间动力学v0.1", "benchmark/spatial_v0.1/DATA_CARD.md", "12场景、36条前缀—未来任务样本"),
        ("Benchmark", "R032", "跨地形空间v0.2", "benchmark/spatial_v0.2/DATA_CARD.md", "32场景、96条远场任务样本"),
        ("消融", "R033", "空间模态与捷径消融", "benchmark/spatial_v0.2/ABLATION.md", "工程特征消融与小样本过拟合诊断"),
        ("消融", "R034", "原始栅格遮蔽", "benchmark/spatial_v0.2/RASTER_ABLATION.md", "训练地形扩充与栅格通道遮蔽"),
        ("文献", "R000", "原型论文与技术依据", "literature/PROTOTYPE_PAPERS.md", "原型方法、数据和模型来源"),
    ]
    rows = []
    for category, run_id, title, path, description in definitions:
        absolute = REPO_ROOT / path
        if not absolute.exists():
            raise FileNotFoundError(absolute)
        rows.append(
            {
                "category": category,
                "runId": "文档" if run_id == "R000" else "legacy " + run_id,
                "title": title,
                "path": path,
                "href": "/" + path.replace("\\", "/"),
                "githubHref": "https://github.com/wrlllll/glof-process-benchmark/blob/main/" + path.replace("\\", "/"),
                "description": description,
                "status": "available",
            }
        )
    return rows


def visualization_rows() -> list[dict[str, str]]:
    definitions = [
        ("全过程反事实", "P0—P4", "visualization/outputs/s4_counterfactual_process_overview_v0.1.png", "visualization/outputs/s4_counterfactual_process_viewer_v0.1.html"),
        ("P1—P3联动", "P1—P3", "visualization/outputs/p1_p2_p3_effect_overview_v0.1.png", "visualization/outputs/p1_p2_p3_effect_overview_v0.1.png"),
        ("二阶地形场", "R029", "artifacts/solver/topographic_swe2d_second_order_comparison_v0.4.png", "artifacts/solver/topographic_swe2d_viewer_v0.3.html"),
        ("时空场序列", "R030", "artifacts/solver/field_bundle_v0.1/synthetic_topographic_wave_v0_1_frame_strip.png", "artifacts/solver/field_bundle_v0.1/synthetic_topographic_wave_v0_1_frame_strip.png"),
        ("栅格遮蔽结果", "R034", "benchmark/spatial_v0.2/raster_ablation_overview.png", "benchmark/spatial_v0.2/RASTER_ABLATION.md"),
        ("Tsho Rolpa参考", "R021", "visualization/outputs/tsho_rolpa_reference_overview_v0.1.png", "visualization/outputs/tsho_rolpa_reference_viewer_v0.1.html"),
    ]
    rows = []
    for title, stage, image_path, target_path in definitions:
        if not (REPO_ROOT / image_path).exists() or not (REPO_ROOT / target_path).exists():
            raise FileNotFoundError(f"Missing visualization: {image_path} or {target_path}")
        rows.append(
            {
                "title": title,
                "stage": stage,
                "image": "/" + image_path,
                "href": "/" + target_path,
            }
        )
    return rows


def process_stage_rows() -> list[dict[str, object]]:
    return [
        {"order": 0, "stage": "P0", "name": "质量体入湖边界", "question": "以什么规模、速度和位置扰动湖体？", "method": "场景边界与过程变量约束", "inputs": "质量体体积、速度、入湖位置、湖面与坝体几何", "outputs": "P1可消费的冲击边界", "currentRole": "过程起点；不把人为场景边界误称为质量体动力学求解", "limitation": "尚未求解滑坡—水体两相全过程"},
        {"order": 1, "stage": "P1", "name": "涌浪生成", "question": "入湖冲击会产生多大的初始涌浪？", "method": "Heller–Hager近场经验关系", "inputs": "P0冲击边界、局部水深与几何", "outputs": "初始波高、特征尺度与时序边界", "currentRole": "为传播模型提供可追溯初始扰动", "limitation": "经验关系不是三维两相流真值"},
        {"order": 2, "stage": "P2", "name": "湖内传播", "question": "涌浪如何穿过湖盆并到达坝前？", "method": "VAW径向基线＋二阶静水保持SWE2D", "inputs": "P1扰动、bathymetry、边界与网格", "outputs": "η(x,y,t)、u/v、到达时间与远场峰值", "currentRole": "从低成本衰减升级为真实二维网格场", "limitation": "当前全湿、合成地形；真实场址垂直基准仍待闭合"},
        {"order": 3, "stage": "P3", "name": "坝顶漫流", "question": "坝前波动何时、以多大流量越过坝顶？", "method": "宽顶堰关系与时序积分", "inputs": "坝前水位/速度过程、坝顶高程和宽度", "outputs": "Q(t)、峰值流量、历时、累计体积和状态", "currentRole": "连接传播与坝坡响应", "limitation": "仅有稳态核组件评测；瞬态越顶与SWE2D接口尚未认证"},
        {"order": 4, "stage": "P4", "name": "侵蚀响应", "question": "漫顶水流是否足以触发并累积坝坡侵蚀？", "method": "超临界剪应力侵蚀筛选", "inputs": "P3水深/速度、坝料抗蚀参数", "outputs": "侵蚀深度区间、阈值状态与证据边界", "currentRole": "提供筛选级响应，不伪造溃口标签", "limitation": "尚未形成可验证的完整溃口演化求解器"},
    ]


def research_content_rows() -> list[dict[str, object]]:
    return [
        {"order": 1, "contentId": "内容一", "title": "P0—P4可执行过程底座", "coreQuestion": "场景、阶段变量与标签依据从哪里来？", "work": "复用过程契约、降阶链、阶段证据、SWE2D与时空数据接口。", "contribution": "已有实验设施：支撑场景与标签，不逐模块声明算法创新。", "deliverable": "R001—R007已完成；P3稳态依据不认证瞬态越顶"},
        {"order": 2, "contentId": "内容二", "title": "局部灾害链多模态Benchmark", "coreQuestion": "模型能否获取中间状态，并将其用于下一阶段判断？", "work": "任务目标为P2—P3局部链；R012已形成接口核查、任务契约和纸面设计。", "contribution": "预期核心贡献：有据阶段连接与受控Benchmark；资格不足时收缩到P2并修改主张。", "deliverable": "R012进行中；标签资格和实际输入包未完成，纸面例不算数据"},
        {"order": 3, "contentId": "内容三", "title": "阶段连接与错误传播诊断", "coreQuestion": "错误来自上游状态、阶段连接，还是推断越界？", "work": "同场景独立、预测状态接续、正确状态辅助及自然接续；纠正后同时记录恢复与退化。", "contribution": "预期核心贡献：诊断协议与模型发现；接续下降不自动证明额外组合缺陷。", "deliverable": "R015—R016待做；特权参考单列，R017新模型为条件项"},
    ]


def simulation_rows() -> list[dict[str, str]]:
    return [
        {"id": "mass", "title": "质量体入湖可视化", "kind": "P0–P1运动学原型", "frames": "连续动画", "coverage": "沿坡运动、接触水面、浸没、排水与动量代理", "meaning": "直观看到质量体何时、从哪里、以什么尺度进入湖中，并调节体积、速度、角度和传递系数", "boundary": "仅为参数化运动学与源项概念演示，尚未写入SWE2D守恒方程"},
        {"id": "process", "title": "P0—P4 全过程仿真", "kind": "弱耦合全过程", "frames": "191帧", "coverage": "质量体边界、涌浪、传播、漫顶、侵蚀", "meaning": "观察模块如何连续驱动、状态如何变化以及反事实如何跨阶段传递", "boundary": "降阶筛选链，不是全耦合CFD"},
        {"id": "pde", "title": "二维地形物理场", "kind": "SWE2D真实网格", "frames": "31帧", "coverage": "bathymetry、自由面与速度场", "meaning": "观察P2传播阶段的真实二维求解网格和一/二阶耗散差异", "boundary": "合成全湿地形，不是自然场址预测"},
        {"id": "reference", "title": "Tsho Rolpa参考数据", "kind": "开放实测与参考模型", "frames": "564帧", "coverage": "测深、12组过程线与P0证据", "meaning": "观察第二案例的数据形态、证据覆盖和当前缺口", "boundary": "参考数据预览，不是本项目完整场址仿真"},
    ]


def source(label: str, files: list[str], component_ids: list[str]) -> dict[str, object]:
    return {
        "label": label,
        "files": files,
        "executedAt": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
        "evidenceFlow": [
            {"title": "Repository evidence", "detail": ", ".join(files)},
            {"title": "Transformation", "detail": "Parsed locally by scripts/build_research_dashboard_data.py"},
        ],
        "metricDefinitions": [
            {
                "label": "研究进展",
                "definition": "Repository-tracked task and experiment state; simulation outputs are model-generated rather than natural-event observations.",
                "componentIds": component_ids,
                "sourceLineage": [{"files": files}],
            }
        ],
    }


def main(argv: list[str] | None = None) -> int:
    tasks = read_tasks()
    statuses = Counter(row["status"] for row in tasks)
    generated_at = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    args = sys.argv[1:] if argv is None else argv
    if "--complete" in args:
        build_status = "complete"
    elif "--updating" in args:
        build_status = "updating"
    elif "--creating" in args:
        build_status = "creating"
    else:
        build_status = "complete"
    snapshot = {
        "id": "glof-research-workbench",
        "title": "GLOF 研究工作台",
        "generatedAt": generated_at,
        "status": "reviewed",
        "buildStatus": build_status,
        "surface": "dashboard",
        "filters": [],
        "queries": {
            "tasks": {
                "rows": tasks,
                "source": source("研究执行跟踪表", ["refine-logs/EXPERIMENT_TRACKER.md"], ["task-table", "task-progress"]),
            },
            "milestones": {
                "rows": milestone_rows(tasks),
                "methods": [{"language": "python", "code": "Group task rows by milestone; completionRate = completed / total."}],
                "source": source("里程碑汇总", ["refine-logs/EXPERIMENT_TRACKER.md", "PROJECT_ROADMAP.md"], ["milestone-progress", "research-flow"]),
            },
            "summary": {
                "rows": [{"totalTasks": len(tasks), "completedTasks": statuses["DONE"], "inProgressTasks": statuses["IN_PROGRESS"], "plannedTasks": statuses["PLANNED"], "conditionalTasks": statuses["CONDITIONAL"], "runNamespace": "mainline-v2"}],
                "source": source("项目状态摘要", ["PROJECT_ROADMAP.md", "README.md", "benchmark/spatial_v0.2/raster_ablation_results.json"], ["summary-kpis"]),
            },
            "benchmarks": {
                "rows": [
                    {"runId": "R022", "version": "低维 v0.1", "scenarios": 18, "samples": 51, "tasks": 3, "families": 3, "scope": "结构化过程链"},
                    {"runId": "R031", "version": "空间 v0.1", "scenarios": 12, "samples": 36, "tasks": 3, "families": 6, "scope": "单地形源位置族"},
                    {"runId": "R032", "version": "空间 v0.2", "scenarios": 32, "samples": 96, "tasks": 3, "families": 4, "scope": "跨合成地形远场"},
                    {"runId": "R034", "version": "训练扩充", "scenarios": 48, "samples": 144, "tasks": 3, "families": 6, "scope": "训练场景与栅格审计"},
                ],
                "source": source("历史pilot版本（legacy-v1编号，非当前正式数据规模）", ["benchmark/v0.1/DATA_CARD.md", "benchmark/spatial_v0.1/DATA_CARD.md", "benchmark/spatial_v0.2/DATA_CARD.md", "benchmark/spatial_v0.2/RASTER_ABLATION.md"], ["benchmark-growth"]),
            },
            "r033": {
                "rows": ablation_rows(R033_PATH, "R033 工程特征"),
                "source": source("R033消融结果", ["benchmark/spatial_v0.2/ablation_results.json"], ["r033-ablation"]),
            },
            "r034": {
                "rows": ablation_rows(R034_PATH, "R034 原始栅格"),
                "source": source("R034遮蔽结果", ["benchmark/spatial_v0.2/raster_ablation_results.json"], ["r034-ablation"]),
            },
            "artifacts": {
                "rows": artifact_rows(),
                "source": source("研究产物入口", ["MANIFEST.md", "README.md"], ["artifact-library"]),
            },
            "visualizations": {
                "rows": visualization_rows(),
                "source": source("可视化产物", ["MANIFEST.md", "visualization/README.md", "artifacts/solver/README.md"], ["visualization-gallery"]),
            },
            "process_stages": {
                "rows": process_stage_rows(),
                "source": source("P0—P4过程定义", ["RESEARCH_ROUTE_CURRENT.md", "artifacts/s1/README.md", "artifacts/s3/README.md"], ["process-chain", "process-detail"]),
            },
            "research_content": {
                "rows": research_content_rows(),
                "source": source("研究内容与贡献", ["PROJECT_OVERVIEW.md", "PROJECT_ROADMAP.md", "RESEARCH_ROUTE_CURRENT.md", "PAPER_INTRODUCTION.md", "artifacts/benchmark/R012_local_chain_task_contract_v0.1.md"], ["research-contents", "thesis-logic"]),
            },
            "simulations": {
                "rows": simulation_rows(),
                "source": source("仿真与参考查看器", ["visualization/outputs/p0_p1_mass_entry_visual_prototype_v0.1.html", "artifacts/s4/R014_R016_visualization_v0.1.md", "artifacts/solver/R027_topographic_well_balanced_swe2d_v0.3.md", "artifacts/s7/R021_Tsho_Rolpa_case_selection_v0.1.md"], ["simulation-workspace"]),
            },
        },
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    app_data_path = APP_DATA_PATH
    if app_data_path.exists():
        current = json.loads(app_data_path.read_text(encoding="utf-8"))
        app_snapshot = {**snapshot, "id": current["id"]}
        app_data_path.write_text(
            json.dumps(app_snapshot, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Wrote {OUTPUT_PATH} with {len(tasks)} tasks and {len(snapshot['queries'])} queries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
