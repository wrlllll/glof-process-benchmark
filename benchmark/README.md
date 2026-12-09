# Benchmark

这里存放任务定义、场景划分、评测指标、基线模型和结果分析。

> 本目录现有版本均为开发pilot，原Run编号属于legacy-v1。当前正式Benchmark尚未冻结；主线计划以仓库根目录README、PROJECT_ROADMAP和refine-logs/MAINLINE_RUN_MAP.json为准。

当前已完成 [GLOF Process Benchmark v0.1](v0.1/DATA_CARD.md)：

- 3 个核心任务：漫顶状态、峰值流量、湖面降低反事实转移；
- 18 个结构化合成场景，展开为 51 条任务样本；
- 训练/验证/测试按有效入湖体积层整体隔离，同一层的降低量变体不会跨 split；
- 每条样本含结构化输入、自然语言描述、无答案 SVG 输入卡和完整 provenance；
- 9 个 JSONL 数据文件、18 张输入卡、可复现规则基线和统一评测入口；
- 质量报告的 9 项检查全部通过。

一键重建：

```powershell
python scripts/build_benchmark_v0_1.py
```

评测自定义预测：

```powershell
python scripts/evaluate_benchmark_predictions.py `
  --task-id T1_OVERTOPPING_STATE `
  --split test `
  --predictions path/to/predictions.jsonl
```

预测文件每行至少包含 `sample_id` 和 `prediction`。首版是协议与数据接口 pilot，不是大规模训练集，也不代表跨湖泊泛化已经成立。

## 空间动力学 pilot v0.1

[GLOF Spatial Dynamics Pilot v0.1](spatial_v0.1/DATA_CARD.md)首次直接使用二维PDE网格场：

- 12个合成场景、6个源位置族、3个前缀—未来任务、36条样本；
- bathymetry＋0—0.40s前缀数组和五时刻PNG输入卡；
- 预测0.40—1.20s未来最大速度、最大水面扰动和速度分级；
- 按完整源位置族隔离train/validation/test，先切分轨迹再抽帧；
- 公开输入不含未来状态，输入与图像哈希、CFL和体积漂移均通过门控；
- 透明前缀摘要基线较强，说明当前pilot用于协议验证而非模型排名。

```powershell
python scripts/build_spatial_benchmark_v0_1.py
python scripts/evaluate_spatial_benchmark_predictions.py `
  --task-id ST1_FUTURE_MAX_SPEED `
  --split test `
  --predictions path/to/predictions.jsonl
```

[Spatial Dynamics Pilot v0.2](spatial_v0.2/DATA_CARD.md)进一步增加4类合成bathymetry并按完整地形族划分：

- 32场景、3个远场任务、96条样本；
- 目标区位于障碍之后`x>=5.2m`，采用反射边界避免周期绕行；
- 预测远场峰值、1mm到达时刻和透射分级；
- 不读取bathymetry的全局摘要基线在test的到达时刻R²仅0.352、透射F1为0.733；
- 该结果说明空间难度已增加，但仍是合成protocol pilot，不是模型排名数据集。

```powershell
python scripts/build_spatial_benchmark_v0_2.py
```

v0.2的[模态与捷径消融](spatial_v0.2/ABLATION.md)比较常数、全局摘要、源区几何和完整工程空间特征：源区几何显著改善到达时刻，但高维bathymetry统计在小样本下使回归变差，因此后续需要增加地形族而非单纯堆特征。

R034进一步把训练扩到6类、48场景，并完成[原始栅格遮蔽](spatial_v0.2/RASTER_ABLATION.md)：动态通道必要，但遮蔽bathymetry或只保留末帧几乎不恶化。该负结果说明下一步应先构造更早prefix与下游地形成对反事实，不宜直接运行大模型。

```powershell
python scripts/run_spatial_raster_ablation_v0_2.py
```
