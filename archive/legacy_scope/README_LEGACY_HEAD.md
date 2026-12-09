> 原仓库首页快照，来源Git提交537cad8（本轮审计前HEAD）。旧状态和计划已失效，保留供追溯。

# GLOF Process Benchmark

冰碛坝冰湖灾害过程知识表示、模块化仿真、全过程可视化与多模态 Benchmark 研究工作区。

## 当前进展

- S1 过程知识与数据规范已完成；
- S2 最小软件闭环已完成，P0—P4 可以一条命令运行；
- 已建立 P0—P4 的 67 个过程变量、10 条状态约束和 7 个候选/参考模型；
- 已建立场景 JSON Schema、合法示例和 5 类非法场景测试；
- 已实现模块替换、上游失败传播、逐阶段 provenance 和统一时间快照；
- S3-P3 v0.1 已完成：接入有文献依据的宽顶堰漫顶适配器，显式记录公式、适用域和不确定性；
- S3-P1 v0.1 已完成：接入 Heller–Hager 近场初始涌浪适配器和八项有效域检查；
- S3-P2 v0.1 已完成：接入 VAW 211 三维径向传播关系及可替换的坝前时序闭合；
- S3-P4 v0.1 已完成：接入超临界剪应力累积侵蚀筛选器，以结构区间表达侵蚀深度且不伪造溃口概率；
- P0 作为场景边界，P1—P4 已连续驱动形成首个低成本弱耦合闭环；
- R013 湖面降低反事实已完成：5 m 受控降低通过 13/13 项最小性与方向性检查，P3 由脉冲漫顶转为不漫顶，P4 由局部侵蚀转为无侵蚀；
- R014—R016 已完成：191 帧同步三维过程场景、P2—P4 过程线、P0—P4 状态图和帧级 provenance 已形成可播放闭环；
- R017—R019 已完成：18 个分层场景全部有效，3/3 漫顶边界搜索成功，反事实最小性与 provenance 完整率均为 100%，方向性违反为 0；
- R022 Benchmark v0.1 已完成：冻结 3 个任务、51 条任务样本、体积层隔离划分、18 张无答案输入卡、透明基线和统一评测器；
- R020 高保真复核前置包已完成：分层选出 9 个审计案例，冻结外部结果契约和比较器；准备度审计为 0/9，明确缺少真实 DEM、bathymetry、垂直基准、触发体和坝料观测，因此 R020 保持进行中；
- R021 第二案例持续推进：Tsho Rolpa 已冻结为 test-only，3 个小型开放资产通过 SHA-256，12 组过程线已提取为共享 P3 指标，24 条证据覆盖 21 个 P0 目标变量；新增 6,651 点 bathymetry＋12 情景＋564 帧离线动态查看器；准备度仍为 3/9，R021 保持进行中；
- R023 阶段级验证设计已完成：建立25条P0—P4验证证据、A1/A2/B/C/D/X分级、独立性和真值角色，并显式保留完整同步现场真值缺口；
- R024 独立阶段评测已完成：P1 98条、P2 246条、P3 7条和P4 4条，共355条；351条可数值评分，P4 4条因同步水力/材料缺失保持不可评分；
- P2自由径向衰减被外部水槽数据明确识别为系统性过衰减：总体MAPE 47.43%、平均偏差 -0.0812 m，且误差随探头距离扩大；
- R025 二维浅水传播原型已完成：湿床平底有限体积核心支持一阶 Rusanov 和二阶 MUSCL–SSPRK2、时变实测边界、CFL/正性/质量诊断和探头输出；
- Bullard 冻结开发切片的24个目标上，二阶0.10 m网格的振幅MAPE为32.19%，低于一阶的52.56%和径向公式的55.48%；峰值时刻MAE为0.343 s；
- R026 在提交`a16afe6`冻结后完成Bullard全部41次、246目标的一次性评测：MAPE 24.56%、MAE 0.03997 m、R² 0.545，峰值时刻MAE 0.305 s；
- R027 带地形v0.3已完成：hydrostatic reconstruction在120×60起伏湖底上将静水自由面误差保持为0、最大伪速度约1.2×10⁻¹⁵ m/s，并生成真实二维网格场查看器；
- R028 已把Tsho Rolpa 6,651个实测点转换为带CRS、NoData和插值距离的50 m相对网格；因垂直基准和岸线未闭合，明确保持`solver_ready=false`；
- R029 地形v0.4已完成：自由水面/速度MUSCL重构与SSP-RK2在保持静水平衡的同时显著减弱一阶耗散；合成算例静水误差1.11×10⁻¹⁶ m、质量残差−1.29×10⁻¹⁶；
- R030 已将31帧、60×120的h/u/v/eta网格轨迹拆分为公开上下文、任务依赖轨迹和默认隐藏目标，单位、维度、哈希与模拟非观测语义齐全；
- R031 首个空间动力学pilot已完成：12个二维场景、6个源位置族、3个前缀—未来任务和36条样本按完整轨迹族隔离；透明基线显示当前设计偏易，只用于协议验证；
- R032 跨bathymetry v0.2已完成：32场景、4地形族、3个远场任务和96条样本；全局摘要基线在到达任务test仅R²0.352，空间难度显著高于v0.1；
- R033 捷径/模态消融已完成：源区几何使到达MAE降低48.4%，但完整bathymetry工程特征在仅2个训练地形族下出现回归过拟合；
- R034 原始栅格遮蔽已完成：训练扩至6类/48场景；动态遮蔽显著恶化，但bathymetry遮蔽和仅末帧几乎不恶化，揭示任务仍有末帧状态捷径；
- 当前自动测试 192/192 通过；R026是已知数据集冻结评测，R027/R029是合成地形数值自检，R028只完成真实数据接入契约，R030—R034是Benchmark接口、pilot与透明基线审计，均不提升为自然场址验证。

## 入口

- [新会话开发交接](HANDOFF.md)：当前范围冻结、已有资产、唯一优先断点、R035下一步和科学边界；
- [当前全部工作总结](CURRENT_WORK_SUMMARY.md)：集中说明已完成工作、定量结果、四类可视化、科学边界和下一步优先级；
- [研究展示前端源码](frontend/research-dashboard/README.md)：按“研究总览—全过程仿真—研究内容—评测证据”浏览本项目；
- [研究展示前端构建产物](frontend/research-dashboard/dist/index.html)：包含质量体入湖、P0—P4、二维地形场与 Tsho Rolpa 四种交互查看器；
- [当前研究路线：空间物理仿真、Benchmark 与多模态模型](RESEARCH_ROUTE_CURRENT.md)
- [P0—P4 阶段级验证协议](artifacts/validation/R023_stagewise_validation_protocol_v0.1.md)
- [P0—P4 验证证据矩阵](artifacts/validation/P0_P4_validation_evidence_matrix_v0.1.csv)
- [R024 P1—P4独立阶段评测](artifacts/validation/R024_independent_stage_evaluation_v0.1.md)
- [P1—P4评测与求解器门槛索引](artifacts/validation/stage_evaluation_index_v0.1.json)
- [R025 二维浅水求解器开发报告](artifacts/solver/R025_swe2d_solver_development_v0.2.md)
- [R025 实测—模拟过程线](artifacts/solver/bullard_h45_v03_timeseries_v0.2.png)
- [R025 多方法振幅比较](artifacts/solver/bullard_amplitude_comparison_v0.2.png)
- [R026 全41次冻结评测](artifacts/solver/R026_locked_all41_evaluation_v0.2.md)
- [R026 全量评测总览](artifacts/solver/bullard_all41_locked_overview_v0.2.png)
- [R027 带地形静水保持求解器](artifacts/solver/R027_topographic_well_balanced_swe2d_v0.3.md)
- [R027 可播放二维网格场](artifacts/solver/topographic_swe2d_viewer_v0.3.html)
- [R028 Tsho Rolpa bathymetry接入门控](artifacts/s7/R028_Tsho_Rolpa_bathymetry_intake_v0.1.md)
- [R028 相对bathymetry网格预览](artifacts/s7/tsho_rolpa_relative_bathymetry_grid_v0.1.png)
- [R029 二阶静水保持地形求解器](artifacts/solver/R029_second_order_topographic_swe2d_v0.4.md)
- [R029 一阶—二阶二维场对比](artifacts/solver/topographic_swe2d_second_order_comparison_v0.4.png)
- [R030 可评测时空场数据契约](artifacts/solver/R030_spatiotemporal_field_bundle_v0.1.md)
- [R030 六时刻固定色标场](artifacts/solver/field_bundle_v0.1/synthetic_topographic_wave_v0_1_frame_strip.png)
- [R031 空间动力学Benchmark数据卡](benchmark/spatial_v0.1/DATA_CARD.md)
- [R031 空间任务总结](artifacts/solver/R031_spatial_dynamics_benchmark_pilot_v0.1.md)
- [R032 跨bathymetry空间Benchmark数据卡](benchmark/spatial_v0.2/DATA_CARD.md)
- [R032 扩难总结](artifacts/solver/R032_cross_bathymetry_spatial_benchmark_v0.2.md)
- [R033 空间模态与捷径消融](benchmark/spatial_v0.2/ABLATION.md)
- [R033 消融总结](artifacts/solver/R033_spatial_modality_ablation_v0.2.md)
- [R034 原始栅格遮蔽结果](benchmark/spatial_v0.2/RASTER_ABLATION.md)
- [R034 研究总结](artifacts/solver/R034_training_expansion_and_raster_masking_v0.2.md)
- [项目总体说明](PROJECT_OVERVIEW.md)
- [总体规划与当前进度](PROJECT_ROADMAP.md)
- [完整工作区导航](WORKSPACE.md)
- [研究执行计划](refine-logs/EXPERIMENT_PLAN.md)
- [当前任务跟踪表](refine-logs/EXPERIMENT_TRACKER.md)
- [原型论文与技术依据](literature/PROTOTYPE_PAPERS.md)
- [S1 规范说明](artifacts/s1/README.md)
- [S2 最小软件闭环](artifacts/s2/README.md)
- [S3 低成本物理适配器总览](artifacts/s3/README.md)
- [S3-P1 初始涌浪适配器](artifacts/s3/P1_impulse_adapter_v0.1.md)
- [S3-P2 径向传播适配器](artifacts/s3/P2_radial_propagation_adapter_v0.1.md)
- [S3-P4 累积侵蚀筛选器](artifacts/s3/P4_excess_shear_erosion_adapter_v0.1.md)
- [R013 湖面降低反事实](artifacts/s3/R013_lake_level_lowering_counterfactual_v0.1.md)
- [R013 机器可读比较报告](artifacts/s3/counterfactual_lake_lowering_summary_v0.1.json)
- [R014—R016 全过程可视化说明](artifacts/s4/R014_R016_visualization_v0.1.md)
- [交互式全过程查看器](visualization/outputs/s4_counterfactual_process_viewer_v0.1.html)
- [全过程静态面板](visualization/outputs/s4_counterfactual_process_overview_v0.1.png)
- [191 帧可追溯清单](visualization/outputs/s4_counterfactual_frame_manifest_v0.1.json)
- [R017—R019 场景库与质量报告](artifacts/s5/R017_R019_scenario_library_v0.1.md)
- [S5 场景目录 CSV](artifacts/s5/scenario_catalog_v0.1.csv)
- [S5 机器可读质量报告](artifacts/s5/quality_report_v0.1.json)
- [Benchmark v0.1 数据卡](benchmark/v0.1/DATA_CARD.md)
- [Benchmark 任务定义](benchmark/v0.1/task_definitions.json)
- [Benchmark 质量报告](benchmark/v0.1/quality_report.json)
- [Benchmark 基线结果](benchmark/v0.1/baseline_results.json)
- [R020 高保真抽样复核协议](artifacts/s6/R020_high_fidelity_audit_protocol_v0.1.md)
- [R020 准备度与质量报告](artifacts/s6/quality_report_v0.1.json)
- [R021 Tsho Rolpa 第二案例选择](artifacts/s7/R021_Tsho_Rolpa_case_selection_v0.1.md)
- [R021 准备度报告](artifacts/s7/readiness_report_v0.1.json)
- [Tsho Rolpa 12 场景 P3 参考指标](artifacts/s7/tsho_rolpa_p3_reference_metrics_v0.1.csv)
- [Tsho Rolpa 过程变量证据映射](artifacts/s7/R021_Tsho_Rolpa_process_evidence_v0.1.md)
- [Tsho Rolpa 过程变量证据表](artifacts/s7/tsho_rolpa_process_evidence_v0.1.csv)
- [Tsho Rolpa 离线动态查看器](visualization/outputs/tsho_rolpa_reference_viewer_v0.1.html)
- [Tsho Rolpa 静态科学面板](visualization/outputs/tsho_rolpa_reference_overview_v0.1.png)
- [P1 效果可视化](visualization/outputs/p1_effect_overview_v0.1.png)
- [P1—P2—P3 联动面板](visualization/outputs/p1_p2_p3_effect_overview_v0.1.png)
- [核心论文精读与过程矩阵](outputs/研究内容1_核心论文精读与过程矩阵_v0.1.md)

## 快速校验

启动研究展示前端：

```powershell
python scripts/serve_research_dashboard.py
```

浏览器访问 `http://127.0.0.1:4173/`。页面里的仿真结果均保留“模型生成/参考数据”边界，不作为自然场址真值。

```powershell
python scripts/validate_s1.py
```

当前校验结果：合法场景通过，5/5 非法场景被正确拒绝。

运行 S2 端到端演示：

```powershell
python scripts/run_s2_demo.py
python scripts/run_s3_p3_demo.py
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
python scripts/run_topographic_swe2d_v0_4_sanity.py
python scripts/build_spatiotemporal_field_bundle_v0_1.py
python scripts/build_spatial_benchmark_v0_1.py
python scripts/build_spatial_benchmark_v0_2.py
python scripts/run_spatial_modality_ablation_v0_2.py
python scripts/run_spatial_raster_ablation_v0_2.py
python visualization/render_p1_effect.py
python visualization/render_p1_p2_p3_effect.py
```

## 研究边界

首版聚焦“崩滑体入湖—涌浪生成与传播—坝体漫顶—坝坡侵蚀响应”的可执行过程链。项目不以自研三维流体求解器或普适坝体侵蚀理论为目标；高保真模型用于少量典型和临界场景复核。

大型 DEM、遥感、网格、仿真缓存和视频不直接提交 Git，需通过数据来源清单或下载脚本重建。
