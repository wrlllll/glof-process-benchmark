# GLOF Process Benchmark v0.1 数据卡

## 1. 定位

本版本把 S5 的 18 个确定性合成场景转成一套可训练、可评测、可追溯的任务协议。它用于验证任务定义、模态接口、无泄漏划分、评测代码和 provenance 是否闭环，不用于宣称大模型性能、自然场景覆盖率或工程危险性预测精度。

## 2. 任务

| 任务 | 类型 | 输入 | 目标 | 主指标 | 样本数 |
|---|---|---|---|---|---:|
| `T1_OVERTOPPING_STATE` | 二分类 | P0/P1 场景与干预输入 | `no_overtopping` / `pulse_overtopping` | Macro-F1 | 18 |
| `T2_PEAK_DISCHARGE` | 非负回归 | P0/P1 场景与干预输入 | P3 峰值漫顶流量，m³/s | MAE | 18 |
| `T3_COUNTERFACTUAL_TRANSITION` | 成对二分类 | 同体积层的零降低基线与降低干预 | 漫顶保留 / 消除 | Macro-F1 | 15 |

下游 `p2_maximum_water_level_elevation_m`、所有 P3/P4 输出和标签均不进入结构化输入。完整字段白名单和禁止字段见 [task_definitions.json](task_definitions.json)。

## 3. 模态

每条单场景样本同时提供：

- `modalities.structured`：机器可读的上游输入；
- `modalities.text`：同一输入的确定性自然语言表达；
- `modalities.image_uri`：720×360 SVG 过程输入卡。

反事实任务提供基线卡和干预卡两张图。SVG 只呈现入湖体积、降低量、超高等输入，不呈现漫顶或流量答案；图中几何是过程坐标示意，不是 DEM、真实湖盆或 CFD 自由液面。三种模态目前包含部分冗余信息，因此首版只能验证多模态接口，不能证明模型获得了真正的跨模态推理能力。

## 4. 数据划分

冻结规则如下：

| Split | 有效入湖体积尺度 | 单场景任务 | 反事实任务 |
|---|---:|---:|---:|
| Train | 0.75 | 6 | 5 |
| Validation | 1.00 | 6 | 5 |
| Test | 1.25 | 6 | 5 |

同一体积层的全部湖面降低变体只进入一个 split。质量审计确认组 ID 和场景哈希在 train/validation/test 间均无交集。测试集实际是“更高有效入湖体积层的压力外推”，不是跨湖泊测试；真正的区域泛化必须等待 R021 引入第二案例后重新划分。

## 5. 数据来源和标签语义

所有样本来自 [S5 场景目录](../../artifacts/s5/scenario_catalog_v0.1.json)，标签由当前注册的 P0–P4 低成本弱耦合链生成。每条样本记录：

- 场景与物理输入哈希；
- 执行 ID、运行路径和代码版本；
- P0–P4 模型 ID、版本和执行状态；
- 原始场景目录位置。

因此标签应解释为“注册模型链在给定合成输入下的输出”，不是现场观测真值，也不是 Palcacocha 的安全性结论。

## 6. 质量检查

[quality_report.json](quality_report.json) 的检查全部通过：

- 三个任务和三个 split 均存在；
- 51 个任务样本 ID 唯一；
- 组 ID 与场景哈希跨 split 无重叠；
- 结构化输入不含目标或下游泄漏字段；
- 分类任务在每个 split 都覆盖两个标签；
- provenance 完整；
- 18 张输入卡均可定位。

这些检查保证数据工程一致性，不等于物理标签准确率。

## 7. 透明基线

基线只在 train 上拟合并在 validation/test 上评测。测试集结果：

| 任务 | 基线 | 主指标 | 辅助结果 |
|---|---|---:|---:|
| T1 | 降低量决策桩 | Macro-F1 = 0.667 | Accuracy = 0.667 |
| T2 | 体积尺度修正的最近降低量 | MAE = 15.605 m³/s | RMSE = 23.865，R² = 0.100 |
| T3 | 降低量决策桩 | Macro-F1 = 0.583 | Accuracy = 0.600 |

完整结果和混淆矩阵见 [baseline_results.json](baseline_results.json)。基线表现较弱是有信息的结果：只根据 0.75 体积层学习到的降低阈值，无法可靠外推到 1.25 体积层；这正是后续扩大物理因子和跨案例数据的理由。

## 8. 文件结构

```text
benchmark/v0.1/
├── DATA_CARD.md
├── task_definitions.json
├── dataset_manifest.json
├── quality_report.json
├── baseline_results.json
├── assets/input_cards/*.svg
└── data/
    ├── T1_OVERTOPPING_STATE/{train,validation,test}.jsonl
    ├── T2_PEAK_DISCHARGE/{train,validation,test}.jsonl
    └── T3_COUNTERFACTUAL_TRANSITION/{train,validation,test}.jsonl
```

重建命令：

```powershell
python scripts/build_benchmark_v0_1.py
```

自定义预测文件采用 JSONL，每行格式：

```json
{"sample_id":"T1_OVERTOPPING_STATE::...","prediction":"pulse_overtopping"}
```

评测命令：

```powershell
python scripts/evaluate_benchmark_predictions.py `
  --task-id T1_OVERTOPPING_STATE `
  --split test `
  --predictions path/to/predictions.jsonl
```

评测器要求预测 ID 与参考 split 精确一致，拒绝缺失、重复、额外 ID、非法分类标签以及负数或非有限回归输出。

## 9. 已知限制与下一版

1. 仅来自一个合成源案例和两个受控因素；
2. 每个 split 只有一个体积层，样本数量极小；
3. 标签继承 P1–P4 降阶模型的结构误差；
4. 输入图卡是结构化变量的冗余渲染，不是遥感、DEM 或真实仿真帧；
5. 当前不应训练或比较大型神经网络，也不应把 test 指标用于论文性能主张。

v0.2 应优先加入第二湖泊案例、更多独立物理因素、临界附近密集样本、适用域外/模型分歧样本以及少量高保真复核标签，然后按湖泊或区域进行真正的组隔离划分。
