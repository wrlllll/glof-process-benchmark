# GLOF Spatial Dynamics Pilot v0.1 数据卡

## 1. 定位

这是本项目首个直接使用二维 PDE 网格场的时空多模态 Benchmark pilot。模型只能看到 bathymetry 与0—0.40s前缀场，需要预测0.40—1.20s的未来统计量。

本版用于验证空间数组、图像、文本、场景级划分、隐藏目标和评测器能否闭环。它不是自然冰湖数据集，不用于宣称模型优越性或现场预测精度。

## 2. 数据与模态

12个场景均由二阶静水保持 SWE2D v0.4 在60×30合成地形网格上生成。每个场景包含25个原始时刻，但公开输入只保存0—0.40s的9帧。

每条样本提供：

- `array_uri`：bathymetry、前缀时间、前缀自由面扰动和前缀速度；
- `image_uri`：bathymetry＋0.00/0.10/0.20/0.30/0.40s五帧固定色标输入卡；
- `structured`：网格形状与前缀截止时刻，不提供初始振幅等答案捷径；
- `text`：不含数值答案的统一任务提示；
- `target`：只供训练或评测器使用的模拟派生标签。

输入卡标题明确写明未来时段隐藏；全部场与标签的证据角色为`model_generated_not_observation`。

## 3. 任务

| 任务 | 类型 | 未来目标 | 主指标 |
|---|---|---|---|
| `ST1_FUTURE_MAX_SPEED` | 非负回归 | t>0.40s最大速度，m/s | MAE |
| `ST2_FUTURE_MAX_SURFACE_ANOMALY` | 非负回归 | t>0.40s最大绝对水面扰动，m | MAE |
| `ST3_FUTURE_SPEED_BAND` | 二分类 | 未来最大速度是否达到0.018m/s | Macro-F1 |

目标范围为：

- 最大速度：0.01262—0.02465m/s；
- 最大绝对水面扰动：0.00547—0.01013m；
- 每个split都同时包含low/high两类。

## 4. 场景级无泄漏划分

6个源位置族、每族2个初始振幅。全部振幅变体必须留在同一split：

| Split | 源位置族 | 场景数 | 每任务样本数 |
|---|---:|---:|---:|
| Train | 4 | 8 | 8 |
| Validation | 1 | 2 | 2 |
| Test | 1 | 2 | 2 |

先按完整轨迹分组，再抽取前缀帧和渲染图片。禁止把同一轨迹的不同帧随机分到不同split。质量报告确认三个split的family集合无交集。

## 5. 质量控制

`quality_report.json`的8项门控全部通过：

- 12个场景与36条任务样本完整；
- 每个family只出现在一个split；
- train/validation/test的family集合互斥；
- 每个split都有low和high；
- 每个输入严格截止于0.40s；
- 所有运行CFL≤0.35；
- 所有相对体积漂移≤1×10⁻¹²；
- 输入NPZ与PNG哈希全部复核通过。

这些是数据与数值质量检查，不是物理真实性认证。

## 6. 透明基线

基线只从公开前缀数组提取两个摘要：前缀最大绝对水面扰动、前缀最大速度。回归采用train最小二乘，分类阈值只在train选择。

测试集结果：

| 任务 | 结果 |
|---|---:|
| ST1未来最大速度 | MAE 0.001303m/s，R² 0.929 |
| ST2未来最大水面扰动 | MAE 0.000115m，R² 0.997 |
| ST3未来速度分级 | Macro-F1 1.000 |

基线很强，说明当前两振幅、单bathymetry受控pilot较容易。它适合检验接口、泄漏和评测代码，但不适合比较大型多模态模型或形成论文性能主张。下一版必须增加地形、源区尺度、方向、频率、边界条件、噪声和模型分歧，并扩大独立场景族。

## 7. 文件结构与复现

```text
benchmark/spatial_v0.1/
├── DATA_CARD.md
├── task_definitions.json
├── scenario_catalog.json        # 含评测目标，不可作为模型输入
├── quality_report.json
├── baseline_results.json
├── inputs/*.npz                 # 仅bathymetry与前缀场
├── assets/input_cards/*.png     # 仅bathymetry与前缀帧
└── data/<TASK>/{train,validation,test}.jsonl
```

重建：

```powershell
python scripts/build_spatial_benchmark_v0_1.py
```

预测文件每行：

```json
{"sample_id":"ST1_FUTURE_MAX_SPEED::SPATIAL_011","prediction":0.02}
```

评测：

```powershell
python scripts/evaluate_spatial_benchmark_predictions.py `
  --task-id ST1_FUTURE_MAX_SPEED `
  --split test `
  --predictions path/to/predictions.jsonl
```

评测器拒绝缺失、额外或重复ID，拒绝非法分类标签以及负数/非有限回归值。

## 8. 限制与允许主张

允许声称：首个二维时空多模态任务、场景级隔离协议、前缀—未来评测和透明基线已经跑通。

不能声称：已经评测任一多模态大模型、已经证明跨地形泛化、标签是实验或现场真值、该小型pilot足以支撑模型排名。
