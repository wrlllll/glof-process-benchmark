# 研究内容一实验日志

## E001 — P3 参数包络与速度水头消融

- 日期：2026-11-27
- 对应模块：`P3_BROAD_CRESTED_WEIR_V0_1`
- 场景：`PALCACOCHA_TOY_001`
- 目的：验证 `C`、`L` 的解析缩放、单调性，以及速度水头设计选择的实际影响。
- 运行数：10
- 计算资源：CPU，数秒，无 GPU
- 运行命令：`python scripts/run_s3_p3_sensitivity.py`
- 结果文件：
  - `artifacts/s3/p3_sensitivity_results_v0.1.csv`
  - `artifacts/s3/p3_sensitivity_summary_v0.1.json`

### 验收结果

| 检查 | 结果 |
|---|---|
| C 对峰值和体积严格单调 | PASS |
| L 对峰值和体积严格单调 | PASS |
| C×L 线性缩放 | PASS |
| 网格内漫顶状态不变 | PASS |
| 网格内漫顶历时不变 | PASS |
| 加入速度水头不降低峰值 | PASS |
| 加入速度水头不降低体积 | PASS |

### 数值摘要

- 峰值包络：151.015316–748.510698 m³/s；
- 体积包络：1467.86359–7275.49779 m³；
- 最大/最小比：约 4.95652；
- 速度水头对照：峰值 +2.746%，体积 +3.327%，历时 +0.794%。

### 负结果与边界

- `C` 与 `L` 不改变漫顶状态或历时；这不是失败，而是公式结构的预期结果。
- 结果依赖 toy P2，不能作为场址数值证据。
- 有效溢流宽度的三个值是设计倍数，不是现场测量。

## E002 — P1 冲量积适配器与 P1+P3 混合链

- 日期：2026-11-30
- 对应模块：`P1_HELLER_HAGER_IMPULSE_PRODUCT_V0_1`
- 场景：`PALCACOCHA_TOY_001`（合成参数）
- 目的：验证 Heller–Hager 公式、八项有效域检查、越域传播阻断及 P1/P3 接口兼容性。
- 运行数：1 次演示 + 6 项 P1 自动测试
- 计算资源：CPU，数秒，无 GPU
- 运行命令：`python scripts/run_s3_p1_p3_demo.py`
- 方法记录：
  - `literature/P1_method_three_way_scan_v0.1.md`
  - `artifacts/s3/P1_impulse_adapter_v0.1.md`

### 验收结果

| 检查 | 结果 |
|---|---|
| 冲量积与四个响应量匹配手算 | PASS |
| 8 项适用域完整输出 | PASS |
| 越域状态显式标为 out_of_domain | PASS |
| 越域后 P2—P4 停止 | PASS |
| 必要几何或物性输入缺失时失败 | PASS |
| P1/P3 同时替换后原接口可运行 | PASS |

### 数值摘要

- 冲量积参数：1.049355；
- 近场最大波高：28.869255 m；
- 近场最大振幅：23.095404 m；
- 近场最大波周期：20.813941 s；
- P3 峰值流量：935.44793 m³/s；
- P3 漫顶体积：12732.01679 m³。

### 负结果与边界

- P1 输出是冲击区近场最大波，不能直接作为坝前波高。
- E002 运行时 P2 仍是 toy，P1 数值尚未物理地驱动 P3；该演示只证明接口和状态传播成立，后续 E003 已补上低成本 P2。
- 输入宽度、厚度、冲击点水深和水密度是合成假设，尚未完成场址重建与标定。
- 雪崩/冰雪混合体可能系统偏离颗粒滑坡实验标定关系，已作为结构不确定性保留。

## E003 — P2 径向传播适配器与 P1—P2—P3 连续驱动

- 日期：2026-11-30
- 对应模块：`P2_HELLER_HAGER_RADIAL_PROPAGATION_V0_1`
- 场景：`PALCACOCHA_TOY_001`（合成传播几何）
- 目的：验证 VAW 211 径向传播公式、五项有效域检查、solitary-wave 时序闭合，以及 P1 输出能否经 P2 真正驱动 P3。
- 运行数：1 次演示 + 7 项 P2 自动测试
- 计算资源：CPU，数秒，无 GPU
- 运行命令：`python scripts/run_s3_p1_p2_p3_demo.py`
- 方法记录：
  - `literature/P2_method_three_way_scan_v0.1.md`
  - `artifacts/s3/P2_radial_propagation_adapter_v0.1.md`

### 验收结果

| 检查 | 结果 |
|---|---|
| 参考场景逐项复现传播公式 | PASS |
| 5 项适用域完整输出 | PASS |
| 增加距离或偏角时波高不增加 | PASS |
| 越域状态阻断 P3—P4 | PASS |
| 缺失传播几何时显式失败 | PASS |
| `η(t)`、`u(t)` 与到达时间满足闭合 | PASS |
| 物理 P2 对 P3 输出产生实质影响 | PASS |

### 数值摘要

- P1 近场最大波高：28.869255 m；
- 坝前波高：10.579034 m；
- 坝前最大增水：8.463227 m；
- 坝前周期：22.967343 s；
- 到达时间：39.365958 s；
- P3 峰值流量：40.46069 m³/s；
- P3 漫顶体积：95.756269 m³。

### 负结果与边界

- VAW 211 的三维衰减是理想自由径向传播关系，不解析真实湖盆几何。
- `sech²` 水位过程与深度平均速度是独立闭合假设，不是 CFD 结果。
- 传播距离、方向和代表水深尚未由 Palcacocha DEM/实测资料重建。
- P4 仍为 toy；当前只能称 P1—P2—P3 连续驱动，不能称完整物理闭环。

## E004 — P4 超临界剪应力侵蚀筛选与 P1—P4 弱耦合闭环

- 日期：2026-11-30
- 对应模块：`P4_EXCESS_SHEAR_EROSION_SCREEN_V0_1`
- 场景：`PALCACOCHA_TOY_001`（实验类比坝料参数）
- 目的：验证材料抗蚀公式、累积侵蚀结构区间、失稳阈值/完整溃口标签分离，以及 P1—P4 连续驱动。
- 运行数：1 次演示 + 7 项 P4 自动测试
- 计算资源：CPU，数秒，无 GPU
- 运行命令：`python scripts/run_s3_p1_p2_p3_p4_demo.py`
- 方法记录：
  - `literature/P4_method_three_way_scan_v0.1.md`
  - `artifacts/s3/P4_excess_shear_erosion_adapter_v0.1.md`

### 验收结果

| 检查 | 结果 |
|---|---|
| `Kd`、`τc` 和侵蚀率匹配原始公式与单位 | PASS |
| 无漫顶时返回零侵蚀且不要求材料参数 | PASS |
| 缺失材料输入时显式失败 | PASS |
| 埋冰坝体标为域外 | PASS |
| 延长加载不降低侵蚀深度 | PASS |
| 阈值跨越不伪造完整溃口或数字概率 | PASS |
| P1—P4 原接口连续运行 | PASS |

### 数值摘要

- P3 峰值漫顶流量：40.46069 m³/s；
- P3 漫顶体积：95.756269 m³；
- P3 漫顶历时：4.103322 s；
- 临界剪应力：22.191108 Pa；
- 最大坝顶剪应力区间：352.695207–352.743276 Pa；
- 累积侵蚀深度区间：0.000186330–0.000186364 m；
- 侵蚀状态：`local_erosion`；
- 失稳阈值状态：`not_reached`；
- `breach_formed=null`，`erosion_probability=null`。

### 负结果与边界

- 当前 P2 是单脉冲闭合，没有反射波与多波累计加载。
- 坝料参数来自 2026 年水槽研究的实验类比，不是 Palcacocha 现场测试。
- P4 不计算切沟横向扩展、溯源侵蚀、坝坡坍塌、湖面下降或溃口洪峰。
- E003 中“P4 仍为 toy”的状态已由本实验更新；当前是低成本弱耦合闭环，仍不是高保真场址模拟。

## E005 — R013 湖面降低受控反事实

- 日期：2026-12-03
- 场景对：`PALCACOCHA_TOY_001` vs `PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M`
- 目的：验证湖面降低最小干预、P1 不变性、P2 水位基准变化、P3/P4 方向一致性和执行场景可复现性。
- 运行数：2 次成对运行 + 3 项 R013 自动测试
- 计算资源：CPU，数秒，无 GPU
- 运行命令：`python scripts/run_s3_lake_level_lowering_counterfactual.py`
- 方法依据：Sattar et al. (2023) 的人工降水位场景组织与 Reichert et al. (2024) 的 metamorphic testing 思想。

### 验收结果

| 检查组 | 结果 |
|---|---|
| 双场景均完成运行 | PASS |
| 输入变化满足最小性 | PASS |
| P1 输出保持不变 | PASS |
| P2 标量特征不变且绝对水位降低 5 m | PASS |
| P3 峰值、体积、历时和状态不恶化 | PASS |
| P4 剪应力、侵蚀深度和状态不恶化 | PASS |
| 机器可读方向性检查 | 13/13 PASS |
| 两个物化执行场景通过 Scenario Schema | PASS |

### 数值摘要

- 湖面高程：4562 → 4557 m；
- 坝顶超高：8 → 13 m；
- P2 最大水位：4570.463227 → 4565.463227 m；
- P3 状态：`pulse_overtopping` → `no_overtopping`；
- P3 峰值流量：40.460690 → 0 m³/s；
- P3 漫顶体积：95.756269 → 0 m³；
- P4 状态：`local_erosion` → `none`。

### 负结果与边界

- 本轮固定湖容、冲击点水深、湖盆几何和入湖体，只隔离湖面基准/超高效应。
- 当前结果不是 Palcacocha 真实降水位后的危险性预测。
- P2 仍不含湖盆反射、浅化、折射和多波干涉；P4 仍不是完整溃口模型。
- 下一步进入 R014—R016，以该场景对实现同步三维、二维过程线、状态图和帧级 provenance。

## E006 — R014—R016 全过程同步可视化

- 日期：2026-12-03
- 场景对：R013 基线与湖面降低 5 m 执行场景
- 目的：验证三维过程场景、二维诊断、状态图和 provenance 能否在同一原生时间轴上联动。
- 原生帧数：191
- 计算资源：CPU，静态渲染约数秒，无 GPU
- 运行命令：`python visualization/render_s4_counterfactual_process.py`
- 输出：静态 PNG、离线交互 HTML、浏览器预览 PNG、帧级 JSON manifest

### 验收结果

| 检查 | 结果 |
|---|---|
| 基线与反事实 P2/P3 时间轴严格一致 | PASS |
| 基线 P4 191 点与 P2 对齐 | PASS |
| 反事实 P4 `not_applicable` 保持语义并映射为零侵蚀 | PASS |
| P2 水位、速度，P3 流量和 P4 侵蚀同步显示 | PASS |
| P0—P4 状态随帧更新 | PASS |
| 每帧定位模型、版本、状态、变量与源文件 | PASS |
| 时间轴错位自动拒绝 | PASS |
| 静态 PNG 实际图像检查 | PASS |
| HTML 在 Edge 实际渲染 | PASS |
| S4 自动测试 | 4/4 PASS |

### 峰值帧摘要

- 帧：`F0069`；
- 时间：39.365958 s；
- 基线坝前水位：4570.463227 m，相对坝顶 +0.463227 m；
- 反事实坝前水位：4565.463227 m，相对坝顶 −4.536773 m；
- 基线 P3/P4：`overtopping` / `eroding`；
- 反事实 P3/P4：`no_overtopping` / `not_applicable`。

### 负结果与边界

- 未使用真实 DEM 或湖盆网格；三维部分是过程坐标示意。
- 路径进度来自 P2 到达时间，不是数值求解的空间波前。
- 无空间化侵蚀位置、切沟宽度或最终溃口几何。
- 当前可视化完成过程链的多模态表达，不提高底层物理模型保真度。

### 后续含义

R014—R016 完成后，单场景与首个反事实对已经具备机器可读、静态图像和交互时序三种同步模态。下一阶段进入 R017—R019，用批量场景生成和临界搜索检验该表示能否扩展为 Benchmark 数据集。

## E007 — R017—R019 小型场景库与质量控制

- 日期：2026-12-03
- 设计：3 个有效入湖体积尺度 × 6 个湖面降低量
- 执行场景：18
- 临界搜索：3 组二分搜索，容差 0.001 m
- 运行命令：`python scripts/run_s5_scenario_library.py`

### 验收摘要

- 18/18 场景运行成功；
- P3 覆盖 `pulse_overtopping` 与 `no_overtopping`；
- P4 覆盖 `local_erosion` 与 `none`；
- 场景 ID 和物理输入重复率均为 0；
- 必填字段、反事实最小性和 provenance 完整率均为 100%；
- P2 水位、P3 流量/体积和 P4 侵蚀方向性违反数为 0；
- 三组临界搜索全部成功，阈值约 0.540771、1.076050、1.515503 m。

### 边界

这是确定性分层 pilot，不是概率样本；只覆盖两个因素和四类 P3/P4 状态，临界值不能作为工程设计水位。

## E008 — R022 GLOF Process Benchmark v0.1

- 日期：2026-12-03
- 源数据：S5 的 18 个确定性合成场景
- 核心任务：漫顶状态分类、峰值流量回归、湖面降低反事实转移分类
- 数据规模：51 条任务样本、9 个 JSONL split 文件、18 张 SVG 输入卡
- 运行命令：`python scripts/build_benchmark_v0_1.py`

### 划分与防泄漏

- 0.75、1.00、1.25 有效入湖体积层分别作为 train、validation、test；
- 同一体积层的全部湖面降低变体保持在同一 split；
- 组 ID 和场景哈希跨 split 交集均为 0；
- P2 最大水位及全部 P3/P4 输出被禁止进入结构化输入；
- 每条样本保存场景哈希、执行 ID、代码版本和 P0—P4 模型绑定。

### 测试集透明基线

- T1 降低量决策桩：Macro-F1 0.667，Accuracy 0.667；
- T2 体积尺度修正最近降低量：MAE 15.605 m³/s，RMSE 23.865 m³/s，R² 0.100；
- T3 降低量决策桩：Macro-F1 0.583，Accuracy 0.600。

### 验收与边界

质量报告 9 项检查全部通过，预测评测器拒绝缺失、重复、额外 ID、非法标签与无效回归值。当前输入卡是结构化变量的冗余视觉渲染，测试 split 是高体积层压力外推；因此本版本是 Benchmark 协议 pilot，不是大规模多模态训练集或跨区域泛化证据。

## E009 — R020 高保真抽样复核前置包

- 日期：2026-12-03
- Mandatory：5 例
- Extended：4 例
- 外部高保真结果：0
- 运行命令：`python scripts/build_s6_high_fidelity_audit.py`

### 选样

- HF_A01：中央典型漫顶与局部侵蚀；
- HF_A02：中央明确不漫顶控制；
- HF_A03：最大体积强迫与最高低成本峰值流量；
- HF_A04/A05：中央体积层临界两侧；
- HF_B01/B02、HF_B03/B04：低/高体积层临界两侧。

### 已完成

- 每例物化场景输入和 solver request；
- 冻结求解器中立外部结果 JSON Schema；
- 要求记录求解器、版本、配置/输入/网格/产物哈希和运行 provenance；
- 实现状态一致性、水位/峰值流量/体积/侵蚀绝对差和相对差；
- 模板与真实结果严格区分；
- 10 项包完整性检查通过，未伪造外部运行。

### 准备度与状态

9/9 案例缺 toy 引用的实际 DEM、bathymetry、明确垂直基准、观测触发体和场址坝料参数，外部求解器准备度为 0%。因此 R020 状态保持 `IN_PROGRESS_BLOCKED_ON_REAL_INPUTS_AND_EXTERNAL_RUNS`；阻塞来自真实数据与外部运行，不是代码失败。

## E010 — R021 Tsho Rolpa 跨区域接入前置

- 日期：2026-12-03
- 候选：Tsho Rolpa、Imja Tsho、South Lhonak
- 选择：Tsho Rolpa（4.45/5）
- 适用要求准备度：3/9
- 运行命令：`python scripts/build_s7_cross_region_intake.py`

### 选择证据

- Tsho Rolpa 2019 UAV 地形/实测 bathymetry：DOI `10.5285/8e483692-3b65-41d2-a7fd-5a3cd589a71c`；
- Tsho Rolpa 12 组二维水动力输出：DOI `10.5285/f4292d99-de93-4a28-a821-b2a6a826df4c`；
- 两套数据均为 Open Government Licence v3.0；
- 相比 Imja Tsho，Tsho Rolpa 与当前原型的方法来源更独立；
- 相比 South Lhonak，Tsho Rolpa 的 topobathymetry 与许可更直接。

### 小型数据核验

默认下载器获取 3 项、共 7,315,307 字节：

- 6,651 行 bathymetry CSV，SHA-256 `c30620f...30436`；
- EPSG:32645 投影文件，SHA-256 `e74846c...96ed4`；
- 5,999 时间步、12 场景溃口水深/流量 CSV，SHA-256 `c28a44f...c08d`。

12 情景参考峰值流量约 469.18—7,744.64 m³/s；这些是二维模型输出，不是现场观测。

### 状态

已冻结 Tsho Rolpa 为 Benchmark v0.2 的 `held_out_test_only`，但高分辨率地形、绝对垂直基准、湖容、坝体/材料、触发场景和全量空间输出哈希尚未闭合。R021 保持 `IN_PROGRESS_DATA_INTAKE_NOT_VALIDATION_COMPLETE`，没有声称跨区域验证已完成。

## E011 — Tsho Rolpa 12 场景 P3 参考指标提取

- 日期：2026-12-03
- 来源：EIDC `Breach_flow_under_different_GLOF_scenarios.csv`
- 来源 SHA-256：`c28a44fe1e1fa45f4fbba9625607e62c90ea752adfd7312e65c2154f5bf3c08d`
- 数据：5,999 时间点 × 12 水深序列 × 12 流量序列
- 运行命令：`python scripts/extract_tsho_rolpa_reference_metrics.py`

### 结果

- 峰值流量范围：469.18—7,744.64 m³/s；
- 最大溃口水深范围：2.95—19.07 m；
- 梯形积分体积范围：5,316,960.95—32,056,330.25 m³；
- 峰值时刻范围：3,920—9,900 s；
- 12 个场景在匿名三元组内部的水深和峰值次序一致；
- 9 项质量检查全部通过。

### 语义边界

公开机器可读元数据未给出 Scenario 1—12 与 breach 参数的逐项映射，因此所有记录保留匿名编号，`parameter_mapping_status` 为 unresolved；未根据峰值大小猜测物理参数。过程线尾部存在微小正流量，除 `Q>0` 历时外另报告高于峰值 1% 的历时。所有指标均为经验溃口＋二维浅水模型输出，不是观测洪峰。

## E012 — Tsho Rolpa P0 过程变量证据映射

- 日期：2026-12-03
- 来源：ICIMOD/GFDRR/World Bank 2011 报告的 2009 现场调查；EIDC 2019 UAV/测深数据
- 目标变量：21 个湖泊、坝体、坝料和触发 P0 变量
- 证据记录：24
- 运行命令：`python scripts/extract_tsho_rolpa_process_evidence.py`

### 结果

- 11 条 `available`、8 条 `partial`、5 条 `gap`；
- 12 项结构和语义质量检查全部通过；
- 24/24 条记录的 `current_observation_claim=false`；
- 2009 年历史面积 1.537×10⁶ m²、库容 85.94×10⁶ m³、最大水深 133.5 m、超高 5 m、坝顶宽 50 m；
- d50 范围 5—15 mm、内摩擦角 30—40°和 GPR 埋冰证据保留为历史证据；
- 2019 年 6,651 点测深资产保留相对字段 −117.35—0.19 m，不提升为绝对高程或最大水深。

### 语义审计

- 216 m 地貌坝高与 20 m NWS-BREACH 有效高度分别记录；
- 表 8.1 带 `#` 的中心值记录为模型采用值；
- `d90/d30=225` 不映射为 `Cu=d60/d10`；
- 报告明确称主观估计的单位重不转换为饱和密度；
- 黏聚力 0 kN/m³ 因量纲异常不直接转为 0 Pa；
- 悬冰川/滑坡只标为触发假设，不标为已观测事件。

### 状态

证据映射已经完成，但当前场址仿真准备度仍为 false。未闭合项包括绝对垂直基准、2019 面积—水位—库容、当前坝体参数、孔隙比、Cu、饱和密度、量纲一致的黏聚力和入湖体积。R021 保持 `IN_PROGRESS_DATA_INTAKE_NOT_VALIDATION_COMPLETE`。

## E013 — Tsho Rolpa 真实测深与参考模拟动态查看器

- 日期：2026-12-04
- 空间输入：2019 年 6,651 个 bathymetry 点，EPSG:32645
- 时间输入：12 个公开参考情景 × 5,999 个水深/流量时刻
- 显示：1,333 个 bathymetry 点、564 个公共时间帧/情景
- 运行命令：`python visualization/render_tsho_rolpa_reference_viewer.py`

### 完成内容

- 离线 HTML 支持 12 情景切换、时间滑块、播放和速度控制；
- 同步显示当前流量、水深、累计体积、完整序列峰值和精确指标；
- 显示 bathymetry 平面点云、当前情景双过程线和 12 情景峰值关系；
- 页面直接标记 P0 partial、P3 published reference model、P1/P2/P4 unavailable；
- 静态科学面板绑定同一 manifest；
- 显示抽样强制保留所有情景的水深与流量峰值。

### 验收

- 两个源文件 SHA-256 与预置值匹配；
- 12 情景和公共显示时间轴完整；
- 8/8 质量检查通过；
- 4/4 新增可视化测试通过；
- 静态 PNG 已进行实际图像检查；
- HTML 898,959 字节，manifest 1,458,319 字节，均保持为离线文件。

### 语义边界

这是 `reference_data_driven_cross_region_preview_not_completed_local_p0_p4_run`。流量/水深是公开经验溃口＋二维浅水参考模型输出，不是观测洪水；地图是相对 bathymetry 点云，不是时变 CFD 自由液面；参数编号仍匿名；本项目 P1/P2/P4 尚未运行。内置浏览器自动化因 `file://` 协议安全策略未执行，但没有通过其他协议或自动化方式绕过该限制。

