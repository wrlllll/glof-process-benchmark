# Benchmark

这里存放任务定义、场景划分、评测指标、基线模型和结果分析。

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
