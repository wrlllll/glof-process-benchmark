# GLOF Spatial Dynamics Pilot v0.2 数据卡

## 1. 为什么需要v0.2

v0.1已跑通二维前缀—未来任务，但全局前缀摘要在测试集上接近满分，说明单bathymetry、两振幅设计过于规则。v0.2的目标是让未来答案显式依赖空间传播路径，而不是继续增加求解器机理。

本版加入4类合成bathymetry、2个源位置、2个源区宽度和2个振幅，共32场景。x/y边界改为反射边界，防止周期边界让波绕过障碍；目标区固定为`x>=5.20m`，位于坝侧障碍之后。

## 2. 数据与任务

每个场景运行0—1.80s共37帧，公开输入仍只保存0—0.40s的9帧。输入包含bathymetry、前缀自由面扰动和速度；未来数组与目标禁止进入输入。

| 任务 | 类型 | 目标 | 主指标 |
|---|---|---|---|
| `SV2_T1_FAR_FIELD_PEAK` | 非负回归 | 未来远场最大绝对水面扰动 | MAE |
| `SV2_T2_FAR_FIELD_ARRIVAL` | 非负回归 | 远场首次达到1mm扰动的时刻 | MAE |
| `SV2_T3_TRANSMISSION_BAND` | 二分类 | 远场峰值/初始振幅是否达到0.16 | Macro-F1 |

目标实际范围：

- 远场峰值：0.00222—0.01035m；
- 到达时间：0.90—1.40s；
- 透射比：0.0887—0.2299。

所有冻结场景在1.80s前达到远场，因此没有制造“未到达”的删失回归标签。

## 3. 跨地形划分

| Split | Bathymetry族 | 场景数 | 每任务样本数 |
|---|---:|---:|---:|
| Train | TERRAIN_A、TERRAIN_B | 16 | 16 |
| Validation | TERRAIN_C | 8 | 8 |
| Test | TERRAIN_D | 8 | 8 |

同一bathymetry上的全部源位置、宽度和振幅变体只能进入一个split。先切分完整轨迹，再抽取前缀和渲染图片。该规则测试的是合成地形外推协议，不等于自然场址泛化。

## 4. 质量门控

10项检查全部通过：

- 32场景与96条任务样本完整；
- 每类地形只出现在一个split，三个split的地形集合互斥；
- 每个split都覆盖低/高透射；
- 所有输入严格截止0.40s；
- 32个场景均在模拟期内达到远场；
- 配对设计中，仅改变地形可令远场峰值最多变化0.001229m；
- 所有运行CFL≤0.35、相对体积漂移≤1×10⁻¹²；
- 全部NPZ和PNG哈希复核通过。

## 5. 难度诊断基线

基线故意不读取bathymetry空间结构，只使用前缀最大绝对水面扰动和前缀最大速度两个全局量。测试集结果：

| 任务 | v0.2测试结果 |
|---|---:|
| 远场峰值 | MAE 0.000661m，R² 0.875 |
| 远场到达时刻 | MAE 0.1098s，R² 0.352 |
| 透射分级 | Macro-F1 0.733，Accuracy 0.750 |

远场到达与透射任务不再能被简单全局摘要解决，说明v0.2比v0.1更适合检验空间信息利用。不过场景仍只有4类人工地形、32个确定性样本，不能据此训练大模型或建立可靠排名。

## 6. 文件与复现

```text
benchmark/spatial_v0.2/
├── DATA_CARD.md
├── task_definitions.json
├── scenario_catalog.json        # 含评测目标，禁止作为输入
├── quality_report.json
├── baseline_results.json
├── inputs/*.npz
├── assets/input_cards/*.png
└── data/<TASK>/{train,validation,test}.jsonl
```

```powershell
python scripts/build_spatial_benchmark_v0_2.py
python scripts/evaluate_spatial_benchmark_v0_2_predictions.py `
  --task-id SV2_T2_FAR_FIELD_ARRIVAL `
  --split test `
  --predictions path/to/predictions.jsonl
```

## 7. 允许主张与下一步

允许声称：跨合成bathymetry的前缀—未来协议、远场任务、场景级无泄漏划分、难度诊断和评测器已经完成。

不能声称：已经评测多模态大模型、合成地形代表真实冰湖、模型输出是观测真值、v0.2足以支撑论文模型排名。

下一步优先加入：真实可用bathymetry子区、地形扰动/噪声、不同边界与前缀长度、多求解器分歧标签，以及图像/数组/文本模态消融。

已完成的透明特征消融见[ABLATION.md](ABLATION.md)：源区几何对远场任务有增益，但完整bathymetry工程特征在当前小训练集上出现回归过拟合。
