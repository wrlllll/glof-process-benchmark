# 冰湖灾害过程知识与多模态 Benchmark 研究工作区

> 历史快照（2026-12-09审计前）。其中状态、编号、下一步和预期贡献已被当前根目录 README、PROJECT_ROADMAP 与主线跟踪表取代；仅供追溯，不用于继续开发。

这是本研究的统一入口。后续文献整理、过程规范、仿真代码、可视化、场景库和 Benchmark 均从这里进入。

## 当前状态

- 当前阶段：R001—R019、R022—R034 已完成，主线首版闭环；R020/R021 前置包均已完成，但真实场址外部复核和跨区域运行仍未完成；
- 已完成：研究计划、核心论文精读、67 个过程变量、状态约束、模型注册表、场景 Schema和低成本弱耦合闭环；
- 自动校验：合法场景通过，5 类非法场景均被正确拒绝；
- 软件验证：P0—P4、反事实、同步可视化、场景库、Benchmark、高保真契约、跨区域 intake、公开参考过程线解析、Tsho Rolpa 查看器、验证证据门控、独立阶段评测、二维传播、二阶地形静水保持、bathymetry网格门控、时空场数据包、两版空间任务pilot、透明模态消融和研究展示前端全部可运行，192项自动测试通过；
- 已接入首个有文献依据的低成本物理模块：P3 宽顶堰漫顶适配器；
- P3 参数包络与速度水头消融已完成，10 次运行和 7 项检查全部通过；
- 已接入 P1 Heller–Hager 近场初始涌浪适配器，并完成八项有效域检查；
- 已接入 P2 VAW 211 三维径向传播适配器，并完成五项有效域检查及坝前时序闭合；
- 已接入 P4 超临界剪应力累积侵蚀筛选器，以结构区间和阈值状态替代确定性溃口伪标签；
- P0 作为场景输入边界，P1—P4 已连续驱动；该闭环仍是降阶筛选链，不是场址高保真危险性真值；
- 湖面降低 5 m 的受控反事实通过 13/13 项检查，P3 脉冲漫顶转为不漫顶，P4 局部侵蚀转为无侵蚀；
- 191 个原生时间帧已映射为同步三维过程场景、二维过程线、P0—P4 状态图和逐帧 provenance；
- 18 个分层场景全部有效，3/3 临界搜索成功，方向性违反为 0；
- Benchmark v0.1 已冻结 3 个任务、51 条任务样本、无泄漏体积层划分、18 张输入卡、基线与统一评测器；
- R020 已选出 9 个分层审计案例并冻结结果 Schema、提交校验器和差异指标，但 9/9 缺真实 DEM、bathymetry、垂直基准、触发体及坝料观测；
- R021 已选择 Tsho Rolpa 作为 test-only 第二案例，核验 3 个开放小型资产，完成 21 个 P0 目标变量的证据/缺口映射，并提取 12 组 P3 参考指标和参考数据查看器；9 项适用要求中仍只有 3 项 ready；
- R023 已建立25条阶段级验证证据和比较协议，明确A1/A2/B/C/D/X等级、独立性、真值角色和主张上限；
- R024 已把独立证据转换为355条机器可读案例：P1—P3共351条完成数值评分，P4 4条保留明确观测输入缺口；P2径向律的系统过衰减已量化；
- R025 已形成二维浅水传播 v0.2：一阶/二阶有限体积、实测边界、CFL/质量/正性门控和多探头评分均可运行；冻结24目标开发切片上二阶MAPE为32.19%，峰值时刻MAE为0.343 s；
- R026 已在v0.2冻结后一次性运行Bullard全部41次、246目标：MAPE 24.56%、R² 0.545、峰值时刻MAE 0.305 s，所有运行通过CFL和正性门控；
- R027 已建立v0.3 bathymetry静水保持框架：起伏湖底静水误差为0、动态周期体积残差为0，并生成31帧真实二维网格场查看器；
- R028 已为Tsho Rolpa实测点建立50 m相对网格契约；51×50格中455格满足凸包与距离门槛，垂直基准/岸线未闭合使`solver_ready=false`；
- R029 已完成二阶静水保持地形重构；合成动态算例中二阶保留峰值0.00837m、一阶仅0.00295m，且静水和质量门控通过；
- R030 已完成可评测时空场数据契约；31帧轨迹与空间目标分包保存，公开/隐藏角色、单位、维度、哈希和先切分后渲染规则明确；
- R031 已冻结首个二维前缀—未来pilot：12场景、3任务、36样本按6个完整源位置族隔离；透明基线过强，下一版需增加地形和过程因素；
- R032 已扩为32场景、4地形族和96条远场任务样本，反射边界消除周期绕行，全局摘要到达基线test R²降至0.352；
- R033 已完成透明捷径消融：源区几何改善远场任务，完整高维bathymetry特征则出现小样本过拟合；
- R034 已把训练扩至6类/48场景并完成原始栅格遮蔽：动态必要，但bathymetry和完整时间历史尚未显示必要；
- 下一任务：建立更早prefix截止和下游bathymetry成对反事实；通过该门槛后再选少量多模态模型。真实场址仍需闭合垂直基准、岸线和表面DSM。

## 快速入口

### 研究方案与文献

- [当前研究路线：空间物理仿真、Benchmark 与多模态模型](RESEARCH_ROUTE_CURRENT.md)
- [P0—P4 阶段级验证协议](artifacts/validation/R023_stagewise_validation_protocol_v0.1.md)
- [P0—P4 验证证据矩阵](artifacts/validation/P0_P4_validation_evidence_matrix_v0.1.csv)
- [R024 独立阶段评测与求解器门槛](artifacts/validation/R024_independent_stage_evaluation_v0.1.md)
- [阶段评测统一索引](artifacts/validation/stage_evaluation_index_v0.1.json)
- [R025 二维浅水求解器开发报告](artifacts/solver/R025_swe2d_solver_development_v0.2.md)
- [二维求解器产物入口](artifacts/solver/README.md)
- [R026 全41次锁定评测](artifacts/solver/R026_locked_all41_evaluation_v0.2.md)
- [R027 带地形静水保持求解器](artifacts/solver/R027_topographic_well_balanced_swe2d_v0.3.md)
- [R027 可播放二维网格场](artifacts/solver/topographic_swe2d_viewer_v0.3.html)
- [R028 Tsho Rolpa bathymetry接入门控](artifacts/s7/R028_Tsho_Rolpa_bathymetry_intake_v0.1.md)
- [R029 二阶静水保持地形求解器](artifacts/solver/R029_second_order_topographic_swe2d_v0.4.md)
- [R029 一阶—二阶二维场对比](artifacts/solver/topographic_swe2d_second_order_comparison_v0.4.png)
- [R030 可评测时空场数据契约](artifacts/solver/R030_spatiotemporal_field_bundle_v0.1.md)
- [R030 时空场manifest](artifacts/solver/field_bundle_v0.1/synthetic_topographic_wave_v0_1_manifest.json)
- [R031 空间动力学Benchmark数据卡](benchmark/spatial_v0.1/DATA_CARD.md)
- [R031 空间任务总结](artifacts/solver/R031_spatial_dynamics_benchmark_pilot_v0.1.md)
- [R032 跨bathymetry空间Benchmark数据卡](benchmark/spatial_v0.2/DATA_CARD.md)
- [R032 扩难总结](artifacts/solver/R032_cross_bathymetry_spatial_benchmark_v0.2.md)
- [R033 空间模态与捷径消融](benchmark/spatial_v0.2/ABLATION.md)
- [R034 原始栅格遮蔽结果](benchmark/spatial_v0.2/RASTER_ABLATION.md)
- [项目总体说明](PROJECT_OVERVIEW.md)
- [总体规划与当前进度](PROJECT_ROADMAP.md)
- [原型论文与技术依据](literature/PROTOTYPE_PAPERS.md)
- [工作计划与首轮文献清单](outputs/研究内容1_工作计划与首轮文献清单.md)
- [核心论文精读与过程矩阵](outputs/研究内容1_核心论文精读与过程矩阵_v0.1.md)

### 执行管理

- [完整执行计划](refine-logs/EXPERIMENT_PLAN.md)
- [当前任务跟踪表](refine-logs/EXPERIMENT_TRACKER.md)
- [研究产物清单](MANIFEST.md)

### S1 过程规范

- [S1 文件说明](artifacts/s1/README.md)
- [过程变量字典](artifacts/s1/process_variables_v0.1.csv)
- [过程状态与约束](artifacts/s1/process_states_v0.1.yaml)
- [模型注册表](artifacts/s1/model_registry_v0.1.yaml)
- [场景 JSON Schema](artifacts/s1/scenario_schema_v0.1.json)
- [合法演示场景](artifacts/s1/examples/scenario_valid_minimal.json)
- [自动校验脚本](scripts/validate_s1.py)

### S2 最小软件闭环

- [S2 完成说明](artifacts/s2/README.md)
- [流程源代码](src/glof_pipeline/)
- [端到端演示脚本](scripts/run_s2_demo.py)
- [S2 自动测试](tests/test_s2_pipeline.py)

### S3 低成本物理模块

- [S3-P3 方法、证据与适用域](artifacts/s3/README.md)
- [P3 模型注册增量](artifacts/s3/model_registry_delta_v0.1.yaml)
- [P3 物理适配器](src/glof_pipeline/physics_modules.py)
- [S3-P3 自动测试](tests/test_s3_p3_overtopping.py)
- [S3-P3 演示脚本](scripts/run_s3_p3_demo.py)
- [P1 方法三段式扫描](literature/P1_method_three_way_scan_v0.1.md)
- [S3-P1 方法、域与验证](artifacts/s3/P1_impulse_adapter_v0.1.md)
- [P1+P3 混合链演示](scripts/run_s3_p1_p3_demo.py)
- [P2 方法三段式扫描](literature/P2_method_three_way_scan_v0.1.md)
- [S3-P2 方法、域与验证](artifacts/s3/P2_radial_propagation_adapter_v0.1.md)
- [P1—P2—P3 联动演示](scripts/run_s3_p1_p2_p3_demo.py)
- [S3-P2 自动测试](tests/test_s3_p2_propagation.py)
- [P4 方法三段式扫描](literature/P4_method_three_way_scan_v0.1.md)
- [S3-P4 方法、域与验证](artifacts/s3/P4_excess_shear_erosion_adapter_v0.1.md)
- [P1—P4 连续演示](scripts/run_s3_p1_p2_p3_p4_demo.py)
- [S3-P4 自动测试](tests/test_s3_p4_erosion.py)
- [R013 湖面降低反事实说明](artifacts/s3/R013_lake_level_lowering_counterfactual_v0.1.md)
- [R013 机器可读比较报告](artifacts/s3/counterfactual_lake_lowering_summary_v0.1.json)
- [R013 成对场景执行脚本](scripts/run_s3_lake_level_lowering_counterfactual.py)
- [R013 自动测试](tests/test_s3_counterfactual.py)
- [R014—R016 方法与验收](artifacts/s4/R014_R016_visualization_v0.1.md)
- [S4 产物入口](artifacts/s4/README.md)
- [S4 交互查看器](visualization/outputs/s4_counterfactual_process_viewer_v0.1.html)
- [S4 静态面板](visualization/outputs/s4_counterfactual_process_overview_v0.1.png)
- [S4 191 帧清单](visualization/outputs/s4_counterfactual_frame_manifest_v0.1.json)
- [S4 生成脚本](visualization/render_s4_counterfactual_process.py)
- [S4 自动测试](tests/test_s4_visualization.py)
- [R017—R019 方法与结果](artifacts/s5/R017_R019_scenario_library_v0.1.md)
- [S5 场景目录](artifacts/s5/scenario_catalog_v0.1.csv)
- [S5 临界搜索](artifacts/s5/critical_lowering_results_v0.1.json)
- [S5 质量报告](artifacts/s5/quality_report_v0.1.json)
- [S5 自动测试](tests/test_s5_scenario_library.py)
- [Benchmark v0.1 数据卡](benchmark/v0.1/DATA_CARD.md)
- [Benchmark v0.1 任务定义](benchmark/v0.1/task_definitions.json)
- [Benchmark v0.1 数据清单](benchmark/v0.1/dataset_manifest.json)
- [Benchmark v0.1 质量报告](benchmark/v0.1/quality_report.json)
- [Benchmark v0.1 基线结果](benchmark/v0.1/baseline_results.json)
- [Benchmark 构建脚本](scripts/build_benchmark_v0_1.py)
- [Benchmark 预测评测器](scripts/evaluate_benchmark_predictions.py)
- [Benchmark 自动测试](tests/test_s6_benchmark.py)
- [R020 高保真审计入口](artifacts/s6/README.md)
- [R020 方法、选样和完成判据](artifacts/s6/R020_high_fidelity_audit_protocol_v0.1.md)
- [R020 9 案例清单](artifacts/s6/high_fidelity_audit_cases_v0.1.json)
- [外部求解器结果 Schema](artifacts/s6/high_fidelity_submission_schema_v0.1.json)
- [R020 准备度与质量报告](artifacts/s6/quality_report_v0.1.json)
- [R020 构建脚本](scripts/build_s6_high_fidelity_audit.py)
- [外部结果评测器](scripts/evaluate_high_fidelity_submission.py)
- [R020 前置自动测试](tests/test_s6_high_fidelity_audit.py)
- [R021 跨区域接入入口](artifacts/s7/README.md)
- [Tsho Rolpa 选择与数据证据](artifacts/s7/R021_Tsho_Rolpa_case_selection_v0.1.md)
- [Tsho Rolpa 开放数据清单](artifacts/s7/tsho_rolpa_source_manifest_v0.1.json)
- [R021 准备度报告](artifacts/s7/readiness_report_v0.1.json)
- [Benchmark v0.2 区域划分规则](artifacts/s7/benchmark_v0.2_split_policy_v0.1.json)
- [R021 intake 构建脚本](scripts/build_s7_cross_region_intake.py)
- [Tsho Rolpa 小型数据下载器](scripts/download_tsho_rolpa_open_data.py)
- [R021 前置自动测试](tests/test_s7_cross_region.py)
- [Tsho Rolpa P3 参考指标](artifacts/s7/tsho_rolpa_p3_reference_metrics_v0.1.csv)
- [Tsho Rolpa P3 参考质量报告](artifacts/s7/tsho_rolpa_p3_reference_quality_v0.1.json)
- [P3 参考指标提取脚本](scripts/extract_tsho_rolpa_reference_metrics.py)
- [P3 参考指标自动测试](tests/test_s7_tsho_reference.py)
- [P1 效果可视化面板](visualization/outputs/p1_effect_overview_v0.1.png)
- [P1 可视化底层数据](visualization/outputs/p1_effect_summary_v0.1.json)
- [P1—P2—P3 联动面板](visualization/outputs/p1_p2_p3_effect_overview_v0.1.png)
- [P1—P2—P3 联动底层数据](visualization/outputs/p1_p2_p3_effect_summary_v0.1.json)
- [P3 参数包络计划](artifacts/s3/p3_sensitivity_plan.md)
- [P3 参数包络结果](artifacts/s3/p3_sensitivity_results_v0.1.csv)
- [S3 阶段发现](artifacts/s3/findings.md)
- [二维浅水传播核心](src/glof_pipeline/shallow_water_2d.py)
- [Bullard 求解器评测适配](src/glof_pipeline/solver_evaluation.py)
- [R025 实测—模拟过程线](artifacts/solver/bullard_h45_v03_timeseries_v0.2.png)
- [R025 多方法振幅比较](artifacts/solver/bullard_amplitude_comparison_v0.2.png)
- [R025 网格收敛图](artifacts/solver/swe2d_convergence_v0.2.png)
- [实验日志](refine-logs/EXPERIMENT_LOG.md)

## 目录结构

```text
pi/
├── WORKSPACE.md          # 统一入口
├── outputs/              # 研究方案、文献笔记和阶段报告
├── refine-logs/          # 执行计划与任务跟踪
├── artifacts/s1/         # 变量、状态、Schema和模型注册表
├── artifacts/s4/         # 全过程同步可视化方法与验收说明
├── literature/           # 后续结构化论文精读与证据表
├── src/                  # S2开始的流程代码和模块适配器
├── tests/                # Schema、约束、模块和回归测试
├── data/                 # 本地数据入口；大文件不提交Git
├── visualization/        # 可视化配置、渲染脚本和轻量示例
├── benchmark/            # 场景任务、数据划分和评测代码
├── scripts/              # 独立检查和维护脚本
└── MANIFEST.md           # 产物追踪
```

## 当前执行命令

```powershell
python scripts/validate_s1.py
python -m unittest discover -s tests -v
python scripts/run_s2_demo.py
python scripts/run_s3_p3_demo.py
python scripts/run_s3_p3_sensitivity.py
python scripts/run_s3_p1_p3_demo.py
python scripts/run_s3_p1_p2_p3_demo.py
python scripts/run_s3_p1_p2_p3_p4_demo.py
python scripts/run_s3_lake_level_lowering_counterfactual.py
python visualization/render_s4_counterfactual_process.py
python scripts/run_s5_scenario_library.py
python scripts/build_benchmark_v0_1.py
python scripts/build_s6_high_fidelity_audit.py
python scripts/build_s7_cross_region_intake.py
python scripts/extract_tsho_rolpa_reference_metrics.py
python scripts/build_stage_evaluation_cases.py
python scripts/build_p2_stage_evaluation_cases.py
python scripts/build_p3_p4_stage_evaluation_cases.py
python scripts/build_stage_evaluation_index.py
python scripts/run_swe2d_sanity.py
python scripts/run_bullard_swe2d_diagnostic.py
python scripts/run_bullard_swe2d_v0_2_diagnostic.py
python scripts/run_swe2d_convergence.py
python scripts/plot_swe2d_diagnostics.py
python scripts/run_bullard_swe2d_locked_evaluation.py
python scripts/plot_locked_solver_evaluation.py
python scripts/run_topographic_swe2d_sanity.py
python scripts/build_tsho_bathymetry_intake.py
python visualization/render_p1_effect.py
python visualization/render_p1_p2_p3_effect.py
```

## 工作原则

1. 首版只覆盖 P0—P4，不自研三维流体求解器；
2. 先跑通最小闭环，再接入真实物理模型；
3. 漫顶与溃口是不同标签；
4. 仿真输出必须同时保存适用域、不确定性和来源；
5. 可视化必须能追溯到底层变量，不能只是效果动画；
6. 大型原始数据、仿真缓存和视频不直接提交 Git。

## 下一步

M6/R022 的首版任务、划分、基线和评测器已经完成，R023 阶段级验证设计已经完成。后续按以下顺序推进：

1. 选择未参与架构决策的独立传播数据，保留真正外部测试；
2. 为v0.3加入bathymetry源项并通过严格静水保持和质量门控；
3. 在地形基线固定后再加入摩阻和湿干边界；
4. R020/R021继续补齐真实DEM、垂直基准、湖容、触发体和坝料观测；
5. 接入真实或可信空间模态后再扩大Benchmark和开展多模态模型对比。
