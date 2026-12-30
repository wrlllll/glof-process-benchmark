# Research Output Manifest

> **历史产物清单**　以下条目保留原版本语境，不用于判断当前资格。
>
> [研究主线](RESEARCH_ROUTE_CURRENT.md) · [进展](CURRENT_WORK_SUMMARY.md) · [计划](PROJECT_ROADMAP.md) · [U01 数据卡](artifacts/benchmark/unified_v01/README.md) · [R014 复算](artifacts/benchmark/r014/reproduce/README.md)

> 历史产物账本。旧条目的Run编号属于legacy-v1，描述保留当时语义；当前mainline-v2映射与状态见refine-logs/MAINLINE_RUN_MAP.json和EXPERIMENT_TRACKER.md。

| Timestamp | Skill | File | Stage | Description |
|-----------|-------|------|-------|-------------|
| 2026-12-10 | direct mainline and introduction revision | RESEARCH_ROUTE_CURRENT.md; PAPER_INTRODUCTION.md; README.md; PROJECT_ROADMAP.md | research narrative | 确定局部灾害链为研究对象，阶段连接与错误传播为核心问题；贡献与结果仍待验证 |
| 2026-12-10 | direct task-contract development | artifacts/benchmark/R012_local_chain_task_contract_v0.1.md | R012/in progress | 完成纸面契约、P2—P3接口/证据核查、同场景四条件诊断和手工规则设计；尚无合格输入包或新实验结果 |
| 2026-12-10 | direct scope review | RESEARCH_ROUTE_CURRENT.md; README.md; PROJECT_ROADMAP.md | scope/decision | 首篇聚焦P2受控传播Benchmark；底座为设施，核心为任务与诊断；原BF2/BF3退出必做范围，移动质量体与新模型不自动推进 |
| 2026-12-10 | referenced-chat synthesis | RESEARCH_ROUTE_CURRENT.md | scope/candidate | 读取用户指定Benchmark会话，吸收质量审查、可验证评分、多指标和失败诊断；优先评估P2—P3局部链，P3资格未过则回退P2，不恢复完整灾害链 |
| 2026-12-10 | experiment-audit | EXPERIMENT_AUDIT.md; EXPERIMENT_AUDIT.json | audit/unavailable | fresh审阅代理未初始化，未取得独立实验完整性结论；确定性检查不替代该结论，路线文档修订继续完成 |
| 2026-12-10 | direct planning alignment | HANDOFF.md; CURRENT_WORK_SUMMARY.md; refine-logs/EXPERIMENT_PLAN.md; refine-logs/EXPERIMENT_TRACKER.md; refine-logs/MAINLINE_RUN_MAP.json; artifacts/benchmark/task_dependency_matrix_v0.1.json | planning | 保留18项Run与有效资产；R012先任务契约、R013有限开发可行性，G2按主张解释，不强制所有模态/历史增益 |
| 2026-12-10 | direct verification | scripts/build_research_dashboard_data.py; tests/test_research_dashboard_data.py; scripts/audit_research_state.py; frontend/research-dashboard/ | verification/presentation | 展示摘要同步；快照测试隔离正式输出；204项既有测试通过；未运行新的PDE矩阵或MLLM实验，测试不认证任务新颖性和标签有效性 |
| 2026-12-09 | direct audit and repair | README.md; PROJECT_ROADMAP.md; HANDOFF.md; CURRENT_WORK_SUMMARY.md | scope/audit | 统一三部分主线，BF1核心、BF2/BF3有限诊断，区分完整瞬时状态与部分观测时序任务 |
| 2026-12-09 | direct audit and repair | refine-logs/MAINLINE_RUN_MAP.json; refine-logs/EXPERIMENT_TRACKER.md; refine-logs/EXPERIMENT_PLAN.md | planning | 18项mainline-v2映射，覆盖37项legacy工作，R012尚未实施、R017条件性 |
| 2026-12-09 | direct archival | archive/legacy_scope/LEGACY_ASSET_INDEX.md; archive/legacy_scope/pre_audit_20261209/ | archive | 旧路线正文、原消融方案、原敏感性解释完整保留；有效实现和证据继续留在原目录 |
| 2026-12-09 | direct audit and repair | src/glof_pipeline/benchmark_causal_pairs.py; artifacts/benchmark/causal_pair_sensitivity_v0.1.json | validation/correction | 原连续G1=false、探索分类pilot=true；仅修正解释，不更改场景、配置和测量值 |
| 2026-12-09 | direct implementation | scripts/audit_research_state.py; tests/test_benchmark_causal_pairs.py; tests/test_research_dashboard_data.py | validation | 检查Run映射/证据路径/链接和冻结指标一致性，防止替代分类规则冒充原G1 |
| 2026-12-09 | data-analytics:build-dashboard | scripts/build_research_dashboard_data.py; frontend/research-dashboard/src/content/dashboard/ | presentation/correction | 看板三部分研究、当前状态和legacy编号，保留已有展示行为 |
| 2026-12-09 | audit synthesis | artifacts/benchmark/RESEARCH_AUDIT_20261209.md | findings | 整体审计发现、修正、科学边界和未完成事项 |
| 2026-12-07 | ablation-planner + direct synthesis | BENCHMARK_ENGINEERING_FRAMEWORK.md | planning/scope | Benchmark优先工程分层、任务族、Run序列、R035条件性延期与停止规则 |
| 2026-12-07 | direct synthesis | artifacts/benchmark/R036_benchmark_scope_and_task_dependency_v0.1.md; artifacts/benchmark/task_dependency_matrix_v0.1.json | planning/contract | 三任务族、P0—P4停止深度、机器可读依赖和Go/No-Go规则 |
| 2026-12-07 | ablation-planner | artifacts/benchmark/R036_preregistered_ablation_plan_v0.1.md | planning/ablation | 审稿视角的关键消融、运行顺序、门槛、失败动作与算力边界 |
| 2026-12-07 | direct implementation | src/glof_pipeline/benchmark_causal_pairs.py; tests/test_benchmark_causal_pairs.py | implementation/validation | R037开发配对规格、下游地形干预、紧支撑源、保守接触门槛和单元测试 |
| 2026-12-07 | experiment synthesis | artifacts/benchmark/R037_early_cutoff_causal_pairs_v0.1.md | findings | R037几何门槛、未运行PDE边界和下一smoke条件 |
| 2026-12-07 | direct maintenance | scripts/build_research_dashboard_data.py; tests/test_research_dashboard_data.py | implementation/validation | 研究看板支持M7与37项任务，并回归检查R037映射 |
| 2026-12-08 | direct implementation | scripts/run_causal_pair_pilot_v0_1.py; scripts/run_causal_pair_sensitivity_v0_1.py | experiment/validation | R037八场景PDE smoke、细网格与紧CFL敏感性检查 |
| 2026-12-08 | generated results | artifacts/benchmark/causal_pair_pde_smoke_initial_v0.1.json; artifacts/benchmark/causal_pair_pde_smoke_downstream_contrast_v2.json; artifacts/benchmark/causal_pair_sensitivity_downstream_contrast_v2.json | results/negative | 保留初始0/4与第二轮敏感性1/4失败证据 |
| 2026-12-08 | generated results | artifacts/benchmark/causal_pair_pde_smoke_v0.1.json; artifacts/benchmark/causal_pair_sensitivity_v0.1.json | results/validation | 第三轮smoke 4/4、传播状态敏感性3/4，G1通过；连续峰值未通过5倍门槛 |
| 2026-12-07 | direct synthesis | HANDOFF.md | documentation | 新会话交接：范围收敛、资产分类、R035下一步、冻结项与科学边界 |
| 2026-12-07 | direct synthesis | CURRENT_WORK_SUMMARY.md | documentation | 当前全部工作的统一总结：完成度、定量结果、可视化、科学边界与下一步路线 |
| 2026-11-27 12:00 | /experiment-plan | refine-logs/EXPERIMENT_PLAN_20261127_120020.md | implementation | 研究内容一分阶段执行与实验计划 |
| 2026-11-27 12:00 | /experiment-plan | refine-logs/EXPERIMENT_PLAN.md | implementation | latest copy |
| 2026-11-27 12:00 | /experiment-plan | refine-logs/EXPERIMENT_TRACKER_20261127_120020.md | implementation | 研究内容一逐项执行跟踪表 |
| 2026-11-27 12:00 | /experiment-plan | refine-logs/EXPERIMENT_TRACKER.md | implementation | latest copy |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/process_variables_v0.1.csv | implementation | P0-P4过程变量字典v0.1 |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/process_states_v0.1.yaml | implementation | 过程状态、约束和失败码v0.1 |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/model_registry_v0.1.yaml | implementation | 候选与参考模型注册表v0.1 |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/scenario_schema_v0.1.json | implementation | 场景JSON Schema v0.1 |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/examples/scenario_valid_minimal.json | implementation | 通过校验的合成演示场景 |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/examples/invalid/invalid_cases.json | implementation | 五类非法场景变异测试 |
| 2026-11-27 12:11 | direct implementation | scripts/validate_s1.py | implementation | S1结构与语义自动校验脚本 |
| 2026-11-27 12:11 | direct implementation | artifacts/s1/README.md | implementation | S1文件说明与证据边界 |
| 2026-11-27 12:11 | direct implementation | refine-logs/EXPERIMENT_TRACKER_20261127_121129.md | implementation | S1完成后的执行跟踪表快照 |
| 2026-11-27 12:11 | direct implementation | refine-logs/EXPERIMENT_TRACKER.md | implementation | latest copy updated after S1 validation |
| 2026-11-27 12:20 | workspace setup | WORKSPACE.md | implementation | 研究工作区统一入口与导航 |
| 2026-11-27 12:20 | workspace setup | .gitignore | implementation | 排除大型数据、仿真缓存和敏感配置 |
| 2026-11-27 12:20 | workspace setup | literature/README.md | implementation | 文献工作目录说明 |
| 2026-11-27 12:20 | workspace setup | src/README.md | implementation | 流程代码目录说明 |
| 2026-11-27 12:20 | workspace setup | tests/README.md | implementation | 测试目录说明 |
| 2026-11-27 12:20 | workspace setup | data/README.md | implementation | 本地数据目录说明 |
| 2026-11-27 12:20 | workspace setup | visualization/README.md | implementation | 可视化目录说明 |
| 2026-11-27 12:20 | workspace setup | benchmark/README.md | implementation | Benchmark目录说明 |
| 2026-11-27 12:55 | workspace setup | README.md | implementation | GitHub仓库首页与工作区入口 |
| 2026-11-27 13:03 | S2 implementation | pyproject.toml | implementation | Python包与依赖配置 |
| 2026-11-27 13:03 | S2 implementation | src/glof_pipeline/ | implementation | P0-P4模块接口、toy模块、执行器与provenance |
| 2026-11-27 13:03 | S2 implementation | scripts/run_s2_demo.py | implementation | 一条命令运行S2演示 |
| 2026-11-27 13:03 | S2 implementation | tests/test_s2_pipeline.py | implementation | 端到端、替换、失败传播与追溯测试 |
| 2026-11-27 13:03 | S2 implementation | artifacts/s2/README.md | implementation | S2完成说明、运行方式和证据边界 |
| 2026-11-27 13:03 | S2 implementation | refine-logs/EXPERIMENT_TRACKER.md | implementation | R005-R007更新为DONE |
| 2026-11-27 13:03 | S2 implementation | refine-logs/EXPERIMENT_TRACKER_20261127_130302.md | implementation | S2完成后的执行跟踪表快照 |
| 2026-11-27 13:30 | deep-research + direct implementation | artifacts/s3/README.md | research/implementation | P3公式、证据、适用域、限制与验证说明 |
| 2026-11-27 13:30 | direct implementation | artifacts/s3/model_registry_delta_v0.1.yaml | implementation | P3宽顶堰模型注册增量 |
| 2026-11-27 13:30 | direct implementation | src/glof_pipeline/physics_modules.py | implementation | P3低成本物理适配器 |
| 2026-11-27 13:30 | direct implementation | tests/test_s3_p3_overtopping.py | validation | P3解析、异常、替换与反事实测试 |
| 2026-11-27 13:30 | direct implementation | scripts/run_s3_p3_demo.py | implementation | S3-P3 mixed-fidelity演示脚本 |
| 2026-11-27 14:00 | ablation-planner + direct implementation | artifacts/s3/p3_sensitivity_plan.md | experiment design | P3组件消融与参数包络计划，待外部复核 |
| 2026-11-27 14:00 | direct implementation | src/glof_pipeline/sensitivity.py | implementation | P3确定性敏感性运行与汇总逻辑 |
| 2026-11-27 14:00 | direct implementation | scripts/run_s3_p3_sensitivity.py | implementation | P3参数包络一键运行脚本 |
| 2026-11-27 14:00 | direct implementation | tests/test_s3_p3_sensitivity.py | validation | 参数网格、解析缩放与状态不变性测试 |
| 2026-11-27 14:00 | experiment run | artifacts/s3/p3_sensitivity_results_v0.1.csv | results | 9点C×L网格与速度水头消融结果 |
| 2026-11-27 14:00 | experiment run | artifacts/s3/p3_sensitivity_summary_v0.1.json | results | P3参数包络自动检查与数值摘要 |
| 2026-11-27 14:00 | experiment synthesis | artifacts/s3/findings.md | findings | P3敏感性发现与后续含义 |
| 2026-11-27 14:00 | experiment tracking | refine-logs/EXPERIMENT_LOG.md | tracking | P3参数包络实验日志 |
| 2026-11-30 23:00 | deep-research three-way-scan | literature/P1_method_three_way_scan_v0.1.md | research | P1候选方法、反证与实现选择 |
| 2026-11-30 23:00 | direct implementation | artifacts/s1/scenario_schema_v0.1.json | implementation | 增加P1宽度、厚度、冲击水深和水密度字段 |
| 2026-11-30 23:00 | direct implementation | artifacts/s1/process_variables_v0.1.csv | implementation | P1输入变量扩展至54项 |
| 2026-11-30 23:00 | direct implementation | src/glof_pipeline/physics_modules.py | implementation | Heller–Hager P1适配器与有效域检查 |
| 2026-11-30 23:00 | direct implementation | tests/test_s3_p1_impulse.py | validation | P1公式、域、失败传播与接口测试 |
| 2026-11-30 23:00 | direct implementation | scripts/run_s3_p1_p3_demo.py | implementation | P1/P3物理适配器混合链演示 |
| 2026-11-30 23:00 | research synthesis | artifacts/s3/P1_impulse_adapter_v0.1.md | research/implementation | P1公式、输入、域、结果与限制说明 |
| 2026-11-30 23:30 | data-analytics:visualize-data + direct implementation | visualization/render_p1_effect.py | visualization | P1近场效果、空间边界与适用域可视化脚本 |
| 2026-11-30 23:30 | generated visualization | visualization/outputs/p1_effect_overview_v0.1.png | visualization | P1合成示例效果面板 |
| 2026-11-30 23:30 | generated visualization | visualization/outputs/p1_effect_summary_v0.1.json | data | P1效果面板底层定量数据与语义 |
| 2026-11-30 23:50 | deep-research three-way-scan | literature/P2_method_three_way_scan_v0.1.md | research | P2候选方法、几何反证与实现选择 |
| 2026-11-30 23:50 | direct implementation | artifacts/s1/scenario_schema_v0.1.json | implementation | 增加传播距离与方向场景字段 |
| 2026-11-30 23:50 | direct implementation | artifacts/s1/process_variables_v0.1.csv | implementation | 增加P2传播与坝前波参数，变量扩展至59项 |
| 2026-11-30 23:50 | direct implementation | src/glof_pipeline/physics_modules.py | implementation | VAW 211 P2径向传播与时序闭合适配器 |
| 2026-11-30 23:50 | direct implementation | tests/test_s3_p2_propagation.py | validation | P2公式、域、反事实、失败传播与接口测试 |
| 2026-11-30 23:50 | direct implementation | scripts/run_s3_p1_p2_p3_demo.py | implementation | P1—P2—P3连续驱动演示 |
| 2026-11-30 23:50 | research synthesis | artifacts/s3/P2_radial_propagation_adapter_v0.1.md | research/implementation | P2公式、闭合、有效域、结果与限制说明 |
| 2026-11-30 23:55 | data-analytics:visualize-data + direct implementation | visualization/render_p1_p2_p3_effect.py | visualization | P1衰减、坝前过程线与P3漫顶联动脚本 |
| 2026-11-30 23:55 | generated visualization | visualization/outputs/p1_p2_p3_effect_overview_v0.1.png | visualization | P1—P2—P3联动效果面板 |
| 2026-11-30 23:55 | generated visualization | visualization/outputs/p1_p2_p3_effect_summary_v0.1.json | data | 联动面板底层定量数据、闭合与语义 |
| 2026-11-30 23:58 | deep-research three-way-scan | literature/P4_method_three_way_scan_v0.1.md | research | P4侵蚀方法、参数来源、反证与实现选择 |
| 2026-11-30 23:58 | direct implementation | artifacts/s1/scenario_schema_v0.1.json | implementation | 增加P4坝料抗蚀输入字段 |
| 2026-11-30 23:58 | direct implementation | artifacts/s1/process_variables_v0.1.csv | implementation | 增加P4抗蚀参数、侵蚀区间与阈值状态，变量扩展至67项 |
| 2026-11-30 23:58 | direct implementation | src/glof_pipeline/physics_modules.py | implementation | P4超临界剪应力累积侵蚀筛选器 |
| 2026-11-30 23:58 | direct implementation | tests/test_s3_p4_erosion.py | validation | P4公式、域、方向性、阈值语义与全链测试 |
| 2026-11-30 23:58 | direct implementation | scripts/run_s3_p1_p2_p3_p4_demo.py | implementation | P1—P4低成本弱耦合闭环演示 |
| 2026-11-30 23:58 | research synthesis | artifacts/s3/P4_excess_shear_erosion_adapter_v0.1.md | research/implementation | P4公式、单位、区间、结果与限制说明 |
| 2026-11-30 23:58 | experiment synthesis | artifacts/s3/findings.md | findings | P4侵蚀筛选结果与后续反事实含义 |
| 2026-11-30 23:58 | experiment tracking | refine-logs/EXPERIMENT_LOG.md | tracking | P4适配器与P1—P4闭环实验日志 |
| 2026-12-01 00:00 | direct synthesis | PROJECT_OVERVIEW.md | documentation | 项目定位、P0—P4闭环、贡献边界、Benchmark衔接与后续路线总体说明 |
| 2026-12-01 00:30 | direct synthesis | PROJECT_ROADMAP.md | documentation | S0—S7、M0—M6、R001—R022总体规划、当前进度与验收标准 |
| 2026-12-01 00:30 | deep-research + direct synthesis | literature/PROTOTYPE_PAPERS.md | research/documentation | 原型论文、技术报告、实现映射、证据边界与阅读顺序总索引 |
| 2026-12-03 11:15 | direct implementation | src/glof_pipeline/counterfactual.py | implementation | R013 湖面降低反事实生成、成对执行、方向性比较与结果物化 |
| 2026-12-03 11:15 | direct implementation | scripts/run_s3_lake_level_lowering_counterfactual.py | implementation | R013 成对场景一键运行与产物导出 |
| 2026-12-03 11:15 | direct validation | tests/test_s3_counterfactual.py | validation | 最小性、异常输入、方向性与 Scenario Schema 测试 |
| 2026-12-03 11:15 | experiment run | artifacts/s3/counterfactual_lake_lowering_summary_v0.1.json | results | 5 m 湖面降低反事实 13 项自动检查报告 |
| 2026-12-03 11:15 | experiment run | artifacts/s3/scenarios/ | results | 基线与湖面降低场景的物化执行结果 |
| 2026-12-03 11:15 | experiment synthesis | artifacts/s3/R013_lake_level_lowering_counterfactual_v0.1.md | findings | R013 方法、结果、语义修正和边界说明 |
| 2026-12-03 12:30 | data-analytics:visualize-data + direct implementation | src/glof_pipeline/visualization.py | visualization/implementation | 191帧同步模型、静态3D面板、离线交互查看器与provenance catalog |
| 2026-12-03 12:30 | direct implementation | visualization/render_s4_counterfactual_process.py | visualization | R014—R016 一键生成入口 |
| 2026-12-03 12:30 | generated visualization | visualization/outputs/s4_counterfactual_process_overview_v0.1.png | visualization | 峰值帧三维、四组过程线与P0—P4状态静态面板 |
| 2026-12-03 12:30 | generated visualization | visualization/outputs/s4_counterfactual_process_viewer_v0.1.html | visualization | 191帧离线交互全过程查看器 |
| 2026-12-03 12:30 | generated visualization | visualization/outputs/s4_counterfactual_process_viewer_preview_v0.1.png | validation | Edge实际渲染的交互查看器预览 |
| 2026-12-03 12:30 | generated data | visualization/outputs/s4_counterfactual_frame_manifest_v0.1.json | data/provenance | 191帧变量、状态、比较量和provenance引用 |
| 2026-12-03 12:30 | direct validation | tests/test_s4_visualization.py | validation | 时间同步、状态转换、错位拒绝和产物导出测试 |
| 2026-12-03 12:30 | experiment synthesis | artifacts/s4/R014_R016_visualization_v0.1.md | findings | S4方法、验收、结果和边界说明 |
| 2026-12-03 13:00 | experiment-design + direct implementation | src/glof_pipeline/scenario_library.py | implementation | 18场景分层设计、执行、二分临界搜索和质量审计 |
| 2026-12-03 13:00 | direct implementation | scripts/run_s5_scenario_library.py | implementation | R017—R019 一键运行入口 |
| 2026-12-03 13:00 | experiment run | artifacts/s5/scenario_catalog_v0.1.json | results | 一行一个执行场景的机器可读目录 |
| 2026-12-03 13:00 | experiment run | artifacts/s5/scenario_catalog_v0.1.csv | results | 18场景平面目录 |
| 2026-12-03 13:00 | experiment run | artifacts/s5/critical_lowering_results_v0.1.json | results | 三组漫顶临界二分搜索轨迹 |
| 2026-12-03 13:00 | data-analytics:analyze-data-quality | artifacts/s5/quality_report_v0.1.json | validation | 有效率、重复、完整性、最小性、方向性和provenance质量报告 |
| 2026-12-03 13:00 | direct validation | tests/test_s5_scenario_library.py | validation | 设计、异常、临界、质量和状态覆盖测试 |
| 2026-12-03 13:00 | experiment synthesis | artifacts/s5/R017_R019_scenario_library_v0.1.md | findings | 场景库方法、结果和边界说明 |
| 2026-12-03 14:00 | experiment-design + direct implementation | src/glof_pipeline/benchmarking.py | implementation | 任务样本、组隔离划分、输入卡、质量审计、基线与通用评分逻辑 |
| 2026-12-03 14:00 | direct implementation | scripts/build_benchmark_v0_1.py | implementation | Benchmark v0.1 一键可复现构建入口 |
| 2026-12-03 14:00 | direct implementation | scripts/evaluate_benchmark_predictions.py | evaluation | 按任务和 split 严格匹配预测 ID 的统一评分入口 |
| 2026-12-03 14:00 | generated dataset | benchmark/v0.1/data/ | data | 3 个任务、9 个 JSONL split 文件、51 条任务样本 |
| 2026-12-03 14:00 | generated multimodal inputs | benchmark/v0.1/assets/input_cards/ | data/visualization | 18 张无答案 SVG 过程输入卡 |
| 2026-12-03 14:00 | experiment definition | benchmark/v0.1/task_definitions.json | benchmark | 任务、模态、指标、划分与禁止泄漏字段冻结 |
| 2026-12-03 14:00 | data quality | benchmark/v0.1/quality_report.json | validation | 组隔离、哈希隔离、防泄漏、标签覆盖和 provenance 审计 |
| 2026-12-03 14:00 | baseline evaluation | benchmark/v0.1/baseline_results.json | results | 训练集拟合的透明规则基线及 validation/test 指标 |
| 2026-12-03 14:00 | direct validation | tests/test_s6_benchmark.py | validation | 任务、划分、防泄漏、导出、SVG 和预测评分测试 |
| 2026-12-03 14:00 | experiment synthesis | benchmark/v0.1/DATA_CARD.md | documentation | Benchmark v0.1 数据卡、指标、限制与 v0.2 路线 |
| 2026-12-03 15:00 | direct implementation | src/glof_pipeline/high_fidelity_audit.py | implementation | 9案例分层选样、准备度审计、外部结果契约与差异计算 |
| 2026-12-03 15:00 | direct implementation | scripts/build_s6_high_fidelity_audit.py | implementation | R020 前置包一键构建入口 |
| 2026-12-03 15:00 | direct implementation | scripts/evaluate_high_fidelity_submission.py | evaluation | 外部求解器结果校验与低成本参考比较入口 |
| 2026-12-03 15:00 | generated audit package | artifacts/s6/cases/ | data | 5 mandatory＋4 extended 场景输入与 solver request |
| 2026-12-03 15:00 | generated contract | artifacts/s6/high_fidelity_submission_schema_v0.1.json | data contract | 求解器中立的输出、哈希、产物与运行 provenance Schema |
| 2026-12-03 15:00 | generated audit | artifacts/s6/quality_report_v0.1.json | validation | 0/9 外部运行准备度与五类真实输入阻塞统计 |
| 2026-12-03 15:00 | direct validation | tests/test_s6_high_fidelity_audit.py | validation | 选样、Schema、模板语义、差异计算和零伪造结果测试 |
| 2026-12-03 15:00 | experiment synthesis | artifacts/s6/R020_high_fidelity_audit_protocol_v0.1.md | documentation | 求解器映射、案例矩阵、阻塞与 R020 完成判据 |
| 2026-12-03 16:00 | public-evidence comparison + direct implementation | src/glof_pipeline/cross_region.py | implementation | 喜马拉雅候选排序、Tsho Rolpa intake、准备度和 v0.2 划分规则 |
| 2026-12-03 16:00 | direct implementation | scripts/build_s7_cross_region_intake.py | implementation | R021 前置产物一键构建入口 |
| 2026-12-03 16:00 | direct implementation | scripts/download_tsho_rolpa_open_data.py | data acquisition | 小于10MB开放子集下载、大小和SHA-256校验；大型资产默认禁用 |
| 2026-12-03 16:00 | generated decision | artifacts/s7/candidate_comparison_v0.1.json | research design | Tsho Rolpa、Imja Tsho和South Lhonak透明证据排名 |
| 2026-12-03 16:00 | generated data manifest | artifacts/s7/tsho_rolpa_source_manifest_v0.1.json | data provenance | 两套DOI/OGL数据、文件大小、哈希和本地核验摘要 |
| 2026-12-03 16:00 | generated contract | artifacts/s7/cross_region_intake_schema_v0.1.json | data contract | 第二案例证据与准备度接入Schema |
| 2026-12-03 16:00 | generated split policy | artifacts/s7/benchmark_v0.2_split_policy_v0.1.json | benchmark | Tsho Rolpa held-out test-only区域隔离规则 |
| 2026-12-03 16:00 | direct validation | tests/test_s7_cross_region.py | validation | 候选排名、Schema、准备度、大小门控、哈希和可复现导出测试 |
| 2026-12-03 16:00 | experiment synthesis | artifacts/s7/R021_Tsho_Rolpa_case_selection_v0.1.md | documentation | 第二案例选择、数据证据、限制和R021完成判据 |
| 2026-12-03 16:30 | direct implementation | src/glof_pipeline/tsho_reference.py | implementation | EIDC双层表头解析、P3指标、体积积分、历时和质量审计 |
| 2026-12-03 16:30 | direct implementation | scripts/extract_tsho_rolpa_reference_metrics.py | data processing | 公开过程线到共享P3指标的一键提取入口 |
| 2026-12-03 16:30 | derived dataset | artifacts/s7/tsho_rolpa_p3_reference_metrics_v0.1.csv | data | 12个匿名参考情景的峰值、水深、体积、时刻和历时 |
| 2026-12-03 16:30 | data quality | artifacts/s7/tsho_rolpa_p3_reference_quality_v0.1.json | validation | 时间轴、非负值、次序、匿名参数和来源哈希审计 |
| 2026-12-03 16:30 | direct validation | tests/test_s7_tsho_reference.py | validation | 双层表头、指标、哈希、时间异常、匿名语义和导出测试 |
| 2026-12-03 17:30 | public evidence extraction | src/glof_pipeline/tsho_evidence.py | implementation | 2009/2019 湖泊、坝体、材料和触发证据分层映射与质量审计 |
| 2026-12-03 17:30 | direct implementation | scripts/extract_tsho_rolpa_process_evidence.py | data processing | 21 个 P0 目标变量证据包一键生成入口 |
| 2026-12-03 17:30 | derived evidence dataset | artifacts/s7/tsho_rolpa_process_evidence_v0.1.csv | data | 24 条历史现场、模型采用、主观估计、单位异常和缺口记录 |
| 2026-12-03 17:30 | derived evidence package | artifacts/s7/tsho_rolpa_process_evidence_v0.1.json | data/provenance | 来源注册表、证据记录和内容哈希完整包 |
| 2026-12-03 17:30 | data quality | artifacts/s7/tsho_rolpa_process_evidence_quality_v0.1.json | validation | 字典映射、历史语义、单位和关键误用防护审计 |
| 2026-12-03 17:30 | experiment synthesis | artifacts/s7/R021_Tsho_Rolpa_process_evidence_v0.1.md | documentation | Tsho Rolpa P0 证据、语义分层、缺口和下一步说明 |
| 2026-12-03 17:30 | direct validation | tests/test_s7_tsho_evidence.py | validation | 变量覆盖、历史/主观语义、单位异常、坝高分层和可复现导出测试 |
| 2026-12-04 10:00 | data-analytics:visualize-data + direct implementation | src/glof_pipeline/tsho_visualization.py | visualization/implementation | Tsho Rolpa bathymetry、12 情景过程线、保峰抽样、动态 HTML 和静态面板 |
| 2026-12-04 10:00 | direct implementation | visualization/render_tsho_rolpa_reference_viewer.py | visualization | Tsho Rolpa 参考数据查看器一键生成入口 |
| 2026-12-04 10:00 | generated visualization | visualization/outputs/tsho_rolpa_reference_viewer_v0.1.html | visualization | 12 情景、564 帧离线动态查看器 |
| 2026-12-04 10:00 | generated visualization | visualization/outputs/tsho_rolpa_reference_overview_v0.1.png | visualization | 实测测深、参考过程线和峰值关系静态科学面板 |
| 2026-12-04 10:00 | generated data | visualization/outputs/tsho_rolpa_reference_viewer_manifest_v0.1.json | data/provenance | 来源哈希、显示绑定、完整指标、阶段覆盖和质量检查 |
| 2026-12-04 10:00 | direct validation | tests/test_s7_tsho_visualization.py | validation | 数据契约、哈希拒绝、保峰抽样、阶段语义和产物测试 |
| 2026-12-04 10:00 | experiment synthesis | artifacts/s7/R021_Tsho_Rolpa_reference_viewer_v0.1.md | documentation | 查看器功能、数据缩减、语义边界、验证和下一步 |
| 2026-12-04 | basic-research-design + direct synthesis | RESEARCH_ROUTE_CURRENT.md | documentation/research design | 重新区分数据回放、降阶计算和空间物理仿真，冻结六项递进研究内容及二维空间求解优先路线 |
| 2026-12-05 | experiment-design + evidence synthesis | artifacts/validation/P0_P4_validation_evidence_matrix_v0.1.csv | research data | 25条P0—P4现场、重建、实验、模型、合成和缺口证据，显式记录独立性、真值角色和主张上限 |
| 2026-12-05 | experiment-design + direct synthesis | artifacts/validation/R023_stagewise_validation_protocol_v0.1.md | documentation/research design | 阶段级对照、指标、数据隔离、证据等级和全过程验证边界 |
| 2026-12-05 | direct implementation | src/glof_pipeline/validation_evidence.py | implementation | 验证证据矩阵读取、语义审计和质量报告导出 |
| 2026-12-05 | direct implementation | scripts/build_validation_evidence_matrix.py | implementation | R023验证矩阵质量报告一键重建入口 |
| 2026-12-05 | generated validation | artifacts/validation/quality_report_v0.1.json | validation | 记录数、阶段/等级统计、严格外部候选覆盖和14项语义质量门控 |
| 2026-12-05 | direct validation | tests/test_validation_evidence.py | validation | 防止参考模型、合成输入和公式来源被误标为独立现场真值 |
| 2026-12-06 | experiment-bridge + direct implementation | src/glof_pipeline/stage_evaluation.py | implementation/evaluation | P1—P4独立案例构建、质量审计、分层指标和统一开发门槛 |
| 2026-12-06 | public data acquisition | scripts/download_darvenne_2024_data.py | data acquisition | Darvenne 2024 CC BY 4.0颗粒流实验表下载与SHA-256核验 |
| 2026-12-06 | public data acquisition | scripts/download_bullard_2019_data.py | data acquisition | Bullard 2019 CC0 README与41个九探头时序表下载及本地清单 |
| 2026-12-06 | generated evaluation suite | artifacts/validation/stage_evaluation_cases_v0.1.json | validation data | 98条Darvenne P1连续颗粒流独立实验案例 |
| 2026-12-06 | generated evaluation suite | artifacts/validation/p2_stage_evaluation_cases_v0.1.json | validation data | 41次Bullard实验×P2—P7探头的246条传播压力测试案例 |
| 2026-12-06 | generated evaluation suite | artifacts/validation/p3_stage_evaluation_cases_v0.1.json | validation data | 7条Dabral稳态宽顶堰独立组件案例 |
| 2026-12-06 | generated evaluation suite | artifacts/validation/p4_stage_evaluation_cases_v0.1.json | validation data | 4条Balmforth单次/多次越顶侵蚀过程案例及显式输入缺口 |
| 2026-12-06 | experiment run | artifacts/validation/p1_darvenne_2024_results_v0.1.json | results | P1 98条外部实验逐例预测、误差和适用域分层 |
| 2026-12-06 | experiment run | artifacts/validation/p2_bullard_2019_results_v0.1.json | results | P2 246条多探头传播结果，识别随距离增长的系统过衰减 |
| 2026-12-06 | experiment run | artifacts/validation/p3_dabral_2014_results_v0.1.json | results | P3冻结C=1.45的7条稳态流量外部测试 |
| 2026-12-06 | coverage audit | artifacts/validation/p4_balmforth_2008_coverage_v0.1.json | validation | P4四案例数值覆盖率0%，拒绝插补同步水力与材料参数 |
| 2026-12-06 | generated validation index | artifacts/validation/stage_evaluation_index_v0.1.json | validation/decision | 355条案例统一索引和二维传播求解器开发门槛 |
| 2026-12-06 | experiment synthesis | artifacts/validation/R024_independent_stage_evaluation_v0.1.md | findings | P1—P4映射、误差、证据边界与求解器验收要求 |
| 2026-12-06 | direct validation | tests/test_stage_evaluation.py; tests/test_p2_stage_evaluation.py; tests/test_p3_p4_stage_evaluation.py; tests/test_stage_evaluation_index.py | validation | 19项真值、防泄漏、哈希、单位、公式和门槛测试 |
| 2026-12-06 | local-only code review | refine-logs/EXPERIMENT_CODE_REVIEW.md | review | R024目标泄漏、测试集调参、单位和缺失值处理复核 |
| 2026-12-06 | experiment-bridge + direct implementation | src/glof_pipeline/shallow_water_2d.py | implementation/solver | 湿床平底二维浅水一阶Rusanov与二阶MUSCL–SSPRK2、边界、CFL、正性和诊断 |
| 2026-12-06 | direct implementation | src/glof_pipeline/solver_evaluation.py | implementation/evaluation | Bullard实测P1边界、简单波速度闭合、多探头时序与振幅/到达时间评分 |
| 2026-12-06 | direct implementation | scripts/run_swe2d_sanity.py | software verification | 静水、周期质量守恒、CFL、水深正性和状态演化自检 |
| 2026-12-06 | experiment run | artifacts/solver/bullard_swe2d_diagnostic_v0.1.json | results | 一阶0.20m在冻结24目标上的开发诊断 |
| 2026-12-06 | experiment run | artifacts/solver/bullard_swe2d_second_order_diagnostic_v0.2.json | results | 二阶0.10m在相同24目标上的开发诊断和到达时间误差 |
| 2026-12-06 | numerical convergence | artifacts/solver/swe2d_convergence_v0.2.json | validation | H45/V03一阶六级和二阶四级网格收敛矩阵 |
| 2026-12-06 | generated visualization | artifacts/solver/bullard_h45_v03_timeseries_v0.2.png | visualization | P2—P7实测与二阶模拟水位过程线 |
| 2026-12-06 | generated visualization | artifacts/solver/bullard_amplitude_comparison_v0.2.png | visualization | 4次运行上实测、径向、一阶与二阶振幅比较 |
| 2026-12-06 | generated visualization | artifacts/solver/swe2d_convergence_v0.2.png | visualization | 一阶与二阶网格加密误差趋势 |
| 2026-12-06 | experiment synthesis | artifacts/solver/R025_swe2d_solver_development_v0.2.md | findings | 求解器范围、数值自检、实验适配、开发结果、主张边界和下一门槛 |
| 2026-12-06 | direct validation | tests/test_shallow_water_2d.py; tests/test_solver_evaluation.py | validation | 守恒、边界、二阶格式、实测数据读取、幅值和时刻指标测试 |
| 2026-12-06 | locked experiment run | artifacts/solver/bullard_swe2d_locked_all41_v0.2.json | results | 冻结提交a16afe6后41次实验、246目标的一次性全量评测 |
| 2026-12-06 | generated visualization | artifacts/solver/bullard_all41_locked_overview_v0.2.png | visualization | 观测—预测、分探头MAPE、到达时间和残差总览 |
| 2026-12-06 | experiment synthesis | artifacts/solver/R026_locked_all41_evaluation_v0.2.md | findings | 全量指标、分探头误差、质量门控和已知数据集主张边界 |
| 2026-12-06 | direct validation | tests/test_locked_solver_evaluation.py | validation | 冻结提交、41次覆盖、246案例、质量门控、基线比较和主张边界测试 |
| 2026-12-06 | direct implementation | src/glof_pipeline/topographic_shallow_water_2d.py | implementation/solver | 固定bathymetry hydrostatic reconstruction、压力修正、静水保持和地形探头 |
| 2026-12-06 | direct implementation | scripts/run_topographic_swe2d_sanity.py | software verification/visualization | 起伏湖底静水和二维扰动自检、31帧查看器与静态面板生成 |
| 2026-12-06 | generated validation | artifacts/solver/topographic_swe2d_sanity_v0.3.json | validation | lake-at-rest、质量、CFL、正性、帧完整性和主张边界 |
| 2026-12-06 | generated visualization | artifacts/solver/topographic_swe2d_sanity_v0.3.png | visualization | bathymetry、初始/最终自由面和中心线科学面板 |
| 2026-12-06 | generated visualization | artifacts/solver/topographic_swe2d_viewer_v0.3.html | visualization | 31帧真实二维求解场离线播放查看器 |
| 2026-12-07 | direct implementation | visualization/render_mass_entry_visual_prototype.py | visualization | P0–P1参数化质量体入湖运动学原型生成器 |
| 2026-12-07 | generated visualization | visualization/outputs/p0_p1_mass_entry_visual_prototype_v0.1.html | visualization | 可调质量体轨迹、浸没和源项代理的离线播放器；非守恒耦合求解 |
| 2026-12-06 | experiment synthesis | artifacts/solver/R027_topographic_well_balanced_swe2d_v0.3.md | findings | 方法、自检、可视化语义、限制和下一门槛 |
| 2026-12-06 | direct validation | tests/test_topographic_shallow_water_2d.py; tests/test_topographic_solver_artifacts.py | validation | 静水、质量、平底一致性、输入拒绝、探头和产物语义测试 |
| 2026-12-06 | direct implementation | src/glof_pipeline/bathymetry_intake.py | data processing/contract | Tsho Rolpa测深哈希读取、凸包/距离门控IDW、NoData和solver readiness |
| 2026-12-06 | direct implementation | scripts/build_tsho_bathymetry_intake.py | data processing/visualization | 50m相对bathymetry网格与预览一键生成 |
| 2026-12-06 | derived data contract | artifacts/s7/tsho_rolpa_relative_bathymetry_grid_v0.1.json | data/provenance | 51×50网格、455有效格、CRS、垂直语义、插值配置、内容哈希和阻塞原因 |
| 2026-12-06 | generated visualization | artifacts/s7/tsho_rolpa_relative_bathymetry_grid_v0.1.png | visualization | 相对bathymetry网格和数值分布预览 |
| 2026-12-06 | experiment synthesis | artifacts/s7/R028_Tsho_Rolpa_bathymetry_intake_v0.1.md | findings | 实测点网格化、NoData策略、solver_ready=false和下一数据门槛 |
| 2026-12-06 | direct validation | tests/test_bathymetry_intake.py | validation | 来源、CRS、NoData、垂直门控、确定性和配置拒绝测试 |
| 2026-12-06 | direct implementation | src/glof_pipeline/topographic_shallow_water_2d.py | implementation/solver | 自由水面/速度MUSCL重构、hydrostatic reconstruction和SSP-RK2二阶地形格式 |
| 2026-12-06 | direct implementation | scripts/run_topographic_swe2d_v0_4_sanity.py | software verification/visualization | 二阶静水、质量、CFL、正性和一/二阶耗散比较一键运行 |
| 2026-12-06 | generated validation | artifacts/solver/topographic_swe2d_second_order_sanity_v0.4.json | validation | v0.4数值诊断、质量门控与主张边界 |
| 2026-12-06 | generated visualization | artifacts/solver/topographic_swe2d_second_order_comparison_v0.4.png | visualization | 合成bathymetry、初始扰动和一/二阶最终二维场比较 |
| 2026-12-06 | experiment synthesis | artifacts/solver/R029_second_order_topographic_swe2d_v0.4.md | findings | 方法、数值自检、耗散比较、限制和下一门槛 |
| 2026-12-06 | direct validation | tests/test_topographic_shallow_water_2d.py; tests/test_topographic_second_order_artifacts.py | validation | 二阶静水、质量、配置、产物和主张边界测试 |
| 2026-12-06 | direct implementation | src/glof_pipeline/spatiotemporal_field.py | implementation/data contract | 输出时刻采样、context/trajectory/targets分离、单位/维度、数组/文件哈希和质量门控 |
| 2026-12-06 | direct implementation | scripts/build_spatiotemporal_field_bundle_v0_1.py | data processing/visualization | R029合成算例31帧时空包和两张诊断图一键生成 |
| 2026-12-06 | generated field bundle | artifacts/solver/field_bundle_v0.1/ | data/benchmark prototype | 公开初始上下文、任务依赖轨迹、默认隐藏空间目标及机器manifest |
| 2026-12-06 | experiment synthesis | artifacts/solver/R030_spatiotemporal_field_bundle_v0.1.md | findings | 求解器—Benchmark桥接、防泄漏规则、质量结果和下一任务 |
| 2026-12-06 | direct validation | tests/test_spatiotemporal_field.py; tests/test_spatiotemporal_field_artifacts.py | validation | 输出时间、形状、单位、哈希篡改、目标掩膜、可见性和主张边界测试 |
| 2026-12-06 | direct implementation | src/glof_pipeline/spatial_benchmark.py | implementation/benchmark | 12个场景规格、二维前缀模拟、任务目标、分组策略和严格评分函数 |
| 2026-12-06 | direct implementation | scripts/build_spatial_benchmark_v0_1.py | benchmark/data generation | 12场景、36样本、输入NPZ/PNG、质量、基线和JSONL一键构建 |
| 2026-12-06 | direct implementation | scripts/evaluate_spatial_benchmark_predictions.py | evaluation | 三项空间任务的严格外部预测评分入口 |
| 2026-12-06 | generated benchmark | benchmark/spatial_v0.1/ | benchmark/data | 3个二维前缀—未来任务、场景族隔离划分、12张输入卡、基线和质量报告 |
| 2026-12-06 | experiment synthesis | artifacts/solver/R031_spatial_dynamics_benchmark_pilot_v0.1.md | findings | 空间任务结果、基线难度诊断和主张边界 |
| 2026-12-06 | direct validation | tests/test_spatial_benchmark.py; tests/test_spatial_benchmark_artifacts.py | validation | 场景族隔离、前缀截止、目标覆盖、哈希、评分和主张边界测试 |
| 2026-12-06 | direct implementation | src/glof_pipeline/spatial_benchmark_v0_2.py | implementation/benchmark | 4类地形、反射边界、坝后远场目标、地形级划分和严格评分 |
| 2026-12-06 | direct implementation | scripts/build_spatial_benchmark_v0_2.py | benchmark/data generation | 32场景、96样本、32张输入卡、跨地形质量与难度基线一键生成 |
| 2026-12-06 | direct implementation | scripts/evaluate_spatial_benchmark_v0_2_predictions.py | evaluation | v0.2三项空间任务严格评分入口 |
| 2026-12-06 | generated benchmark | benchmark/spatial_v0.2/ | benchmark/data | 跨bathymetry前缀—远场任务、地形族隔离、质量报告和透明基线 |
| 2026-12-06 | experiment synthesis | artifacts/solver/R032_cross_bathymetry_spatial_benchmark_v0.2.md | findings | 周期绕行修正、难度提升结果与下一门槛 |
| 2026-12-06 | direct validation | tests/test_spatial_benchmark_v0_2.py; tests/test_spatial_benchmark_v0_2_artifacts.py | validation | 地形差异、前缀截止、地形隔离、远场目标、哈希、基线难度和主张边界测试 |
| 2026-12-07 | direct implementation | src/glof_pipeline/spatial_ablation.py | implementation/evaluation | 全局摘要、源区几何、bathymetry路径特征、岭回归和训练地形组交叉验证 |
| 2026-12-07 | direct implementation | scripts/run_spatial_modality_ablation_v0_2.py | experiment/evaluation | 四级透明基线消融、test指标与对比图一键生成 |
| 2026-12-07 | generated results | benchmark/spatial_v0.2/ablation_results.json; benchmark/spatial_v0.2/ablation_overview.png | results/visualization | 常数、全局、源区几何和完整空间特征对照 |
| 2026-12-07 | experiment synthesis | benchmark/spatial_v0.2/ABLATION.md; artifacts/solver/R033_spatial_modality_ablation_v0.2.md | findings | 空间增益、过拟合、主张边界和下一步 |
| 2026-12-07 | direct validation | tests/test_spatial_ablation.py; tests/test_spatial_ablation_artifacts.py | validation | 特征、分组正则、源区增益、完整空间回归退化和声明边界测试 |
| 2026-12-07 | ablation-planner + direct implementation | src/glof_pipeline/spatial_raster_ablation.py; scripts/run_spatial_raster_ablation_v0_2.py | experiment/evaluation | 训练地形扩充、低分辨率原始栅格和四组同接口通道遮蔽 |
| 2026-12-07 | generated training expansion | benchmark/spatial_v0.2/training_expansion/ | benchmark/data | 4类新增训练地形、32个前缀NPZ、内容哈希和8项质量检查 |
| 2026-12-07 | generated results | benchmark/spatial_v0.2/raster_ablation_results.json; benchmark/spatial_v0.2/raster_ablation_overview.png | results/visualization | 完整、无bathymetry、无动态和仅末帧原始栅格对照 |
| 2026-12-07 | experiment synthesis | benchmark/spatial_v0.2/RASTER_ABLATION_PLAN.md; benchmark/spatial_v0.2/RASTER_ABLATION.md; artifacts/solver/R034_training_expansion_and_raster_masking_v0.2.md | plan/findings | 冻结消融问题、负结果、主张边界和早截止反事实门槛 |
| 2026-12-07 | direct validation | tests/test_spatial_raster_ablation.py; tests/test_spatial_raster_ablation_artifacts.py | validation | 新地形、块平均、遮蔽接口、哈希、划分和负结果回归测试 |
