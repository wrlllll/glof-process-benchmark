# S5：小型场景库与质量控制

R017—R019 已完成首版确定性分层场景库：3 个有效入湖体积尺度 × 6 个湖面降低量，共 18 个执行场景，并对每个体积层进行二分漫顶临界搜索。

- [方法、结果与边界](R017_R019_scenario_library_v0.1.md)
- [场景目录 JSON](scenario_catalog_v0.1.json)
- [场景目录 CSV](scenario_catalog_v0.1.csv)
- [临界搜索结果](critical_lowering_results_v0.1.json)
- [质量报告](quality_report_v0.1.json)
- [运行脚本](../../scripts/run_s5_scenario_library.py)
- [自动测试](../../tests/test_s5_scenario_library.py)

运行：

```powershell
python scripts/run_s5_scenario_library.py
```

该目录是用于验证场景生成、边界搜索和质量控制的 pilot library，不是自然灾害概率样本或场址风险分布。
