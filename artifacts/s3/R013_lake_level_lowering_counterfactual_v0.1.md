# R013：湖面降低反事实 v0.1

日期：2026-12-03

## 1. 目的

构造“当前湖面—降低湖面”的严格成对场景，验证同一 P0—P4 弱耦合链在最小干预下是否满足预期方向，并为后续临界场景、可视化对比和 Benchmark 反事实任务提供可执行原型。

方法依据包括 [Sattar et al. (2023)](https://doi.org/10.1029/2022JF006826) 的湖面降低情景设计，以及 [Reichert et al. (2024)](https://doi.org/10.5194/hess-28-2505-2024) 的 metamorphic testing 思想。

## 2. 干预定义

基线场景为 `PALCACOCHA_TOY_001`，反事实场景为 `PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M`。

本轮降低湖面 5 m：

| 字段 | 基线 | 反事实 | 含义 |
|---|---:|---:|---|
| 湖面高程 | 4562 m | 4557 m | 目标干预 |
| 坝顶超高 | 8 m | 13 m | 由固定坝顶高程派生 |

除场景元数据、湖面高程和派生超高外，其余物理输入保持不变。程序自动检查实际变化路径，仅允许：

- `environment.lake.surface_elevation_m`；
- `environment.dam.freeboard_m`；
- `scenario_id`、`scenario_type`、`parent_scenario_id` 和 `intervention`。

## 3. 受控反事实边界

这是一个 **freeboard-isolation counterfactual**，不是完整的场址降水位重建。由于当前没有 Palcacocha 湖盆高程—面积—体积曲线，本轮显式固定：

- 湖泊体积；
- 入湖点代表水深；
- 湖盆地形与传播距离；
- 入湖体积、速度、方向和材料；
- 坝体材料；
- P1—P4 模型版本。

因此本轮回答的是：“在触发和波浪标量特征相同的控制条件下，增加 5 m 超高是否降低漫顶与侵蚀响应？”它不能回答真实降水位后湖泊体积、岸线位置、入湖水深和传播几何的联合变化。

## 4. 结果

| 指标 | 基线 | 降低 5 m | 变化 |
|---|---:|---:|---|
| P2 最大坝前水位高程 | 4570.463227 m | 4565.463227 m | −5 m |
| P3 状态 | 脉冲漫顶 | 不漫顶 | 风险状态降低 |
| P3 峰值流量 | 40.460690 m³/s | 0 | 降低至 0 |
| P3 漫顶体积 | 95.756269 m³ | 0 | 降低至 0 |
| P3 漫顶历时 | 4.103322 s | 0 | 降低至 0 |
| P4 状态 | 局部侵蚀 | 无侵蚀 | 风险状态降低 |
| P4 最大剪应力上界 | 352.743276 Pa | 0 | 降低至 0 |
| P4 侵蚀深度上界 | 0.000186364 m | 0 | 降低至 0 |

P1 输出和 P2 的波高、周期、到达时间保持不变；P2 的绝对水位过程线整体降低 5 m。该结果符合本轮“只隔离超高效应”的设计。

## 5. 自动验收

13/13 项检查通过：

1. 两个场景均完成运行；
2. 输入变化满足最小性；
3. 超高增加量等于湖面降低量；
4. P1 输出保持不变；
5. P2 标量波特征保持不变；
6. P2 绝对水位过程线整体降低 5 m；
7. P3 峰值流量不增加；
8. P3 漫顶体积不增加；
9. P3 漫顶历时不增加；
10. P3 状态不恶化；
11. P4 剪应力不增加；
12. P4 侵蚀深度不增加；
13. P4 状态不恶化。

## 6. 流程语义修正

反事实场景中 P3 为“不漫顶”，因此 P4 合理返回 `not_applicable` 和零侵蚀。执行器现将这种物理上正常的终态记为 `completed_with_non_applicable_stages`，整条运行仍为 `succeeded`；只有 `failed`、`insufficient_input` 和 `out_of_domain` 会阻断流程。

这避免了把“治理后无需进行侵蚀评估”误记成“仿真失败”。

## 7. 产物

- `src/glof_pipeline/counterfactual.py`：反事实生成、执行、比较和结果物化；
- `scripts/run_s3_lake_level_lowering_counterfactual.py`：一键运行；
- `tests/test_s3_counterfactual.py`：最小性、异常输入和方向性测试；
- `artifacts/s3/counterfactual_lake_lowering_summary_v0.1.json`：机器可读检查报告；
- `artifacts/s3/scenarios/PALCACOCHA_TOY_001_BASELINE_EXECUTED.json`：实际执行后的基线场景；
- `artifacts/s3/scenarios/PALCACOCHA_TOY_001_LAKE_LEVEL_MINUS_5M_EXECUTED.json`：实际执行后的反事实场景。

运行命令：

```powershell
python scripts/run_s3_lake_level_lowering_counterfactual.py
```

## 8. 下一步

R013 已完成。其后续 R014—R016 也已完成：该场景对已映射到 191 帧同步三维过程场景、二维过程线、过程状态图和逐帧 provenance。当前进入 R017—R019 小型场景库；hypsometry-aware 湖面降低仍保留为后续真实场址扩展。

## AI 使用声明

本实现使用 AI 辅助设计代码、测试和文档。干预语义、数值结果和方向性检查均由仓库代码自动运行获得；正式场址应用前仍需补充湖盆地形和实测输入。
