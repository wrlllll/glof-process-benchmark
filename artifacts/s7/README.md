# S7 / R021 跨区域案例接入

R021 已完成第二案例筛选和数据接入前置，但没有完成跨区域模型验证。

当前状态：`IN_PROGRESS_DATA_INTAKE_NOT_VALIDATION_COMPLETE`。

## 选择结果

第二案例选择尼泊尔 Tsho Rolpa：

- Tsho Rolpa：4.45/5；
- Imja Tsho：3.85/5；
- South Lhonak：3.55/5。

评分用于透明规划，不是对湖泊危险性的排名。Tsho Rolpa 胜出的主要原因是具有开放许可、带 DOI 的 10 cm UAV 地形/实测 bathymetry 数据和 12 组二维水动力输出，同时方法来源与当前 Palcacocha 类原型较独立。

## 已完成

- 冻结候选比较权重和选择理由；
- 建立 Tsho Rolpa 数据来源、许可、文件大小和哈希清单；
- 建立跨区域案例接入 JSON Schema；
- 将 Tsho Rolpa 冻结为 Benchmark v0.2 的 `held_out_test_only`；
- 建立按 region/site/event 隔离的无泄漏划分规则；
- 提供只下载小文件的安全下载器；
- 实际核验 3 个小型资产，共 7,315,307 字节，SHA-256 全部匹配；
- 将 12 组双层表头的溃口过程线解析为共享 P3 指标，质量检查全部通过；
- 从 2009 年现场调查和 2019 年开放测深中生成 24 条过程证据，覆盖 21 个湖泊—坝体—材料—触发变量；
- 将历史现场值、模型采用值、主观估计、单位异常和缺口分层编码，12 项证据质量检查全部通过；
- 建立 Tsho Rolpa 离线动态查看器：6,651 个原始测深点、12 组完整参考情景、5,999 个原始时刻和 564 个保峰显示帧；
- 在界面中显式显示 P0 partial、P3 reference model、P1/P2/P4 unavailable，避免把参考数据预览写成完整现场仿真；
- 识别 6 个未闭合字段，R021 保持进行中。

## 关键文件

- [案例选择与接入说明](R021_Tsho_Rolpa_case_selection_v0.1.md)
- [候选比较](candidate_comparison_v0.1.json)
- [案例接入 Schema](cross_region_intake_schema_v0.1.json)
- [Tsho Rolpa intake](tsho_rolpa_intake_v0.1.json)
- [公开数据来源清单](tsho_rolpa_source_manifest_v0.1.json)
- [准备度报告](readiness_report_v0.1.json)
- [Benchmark v0.2 划分规则](benchmark_v0.2_split_policy_v0.1.json)
- [Tsho Rolpa 12 场景 P3 指标 CSV](tsho_rolpa_p3_reference_metrics_v0.1.csv)
- [Tsho Rolpa 12 场景 P3 指标 JSON](tsho_rolpa_p3_reference_metrics_v0.1.json)
- [P3 参考指标质量报告](tsho_rolpa_p3_reference_quality_v0.1.json)
- [过程变量证据映射说明](R021_Tsho_Rolpa_process_evidence_v0.1.md)
- [过程变量证据 CSV](tsho_rolpa_process_evidence_v0.1.csv)
- [过程变量证据 JSON](tsho_rolpa_process_evidence_v0.1.json)
- [过程变量证据质量报告](tsho_rolpa_process_evidence_quality_v0.1.json)
- [Tsho Rolpa 动态查看器说明](R021_Tsho_Rolpa_reference_viewer_v0.1.md)
- [Tsho Rolpa 离线动态查看器](../../visualization/outputs/tsho_rolpa_reference_viewer_v0.1.html)
- [Tsho Rolpa 静态科学面板](../../visualization/outputs/tsho_rolpa_reference_overview_v0.1.png)
- [Tsho Rolpa 查看器 manifest](../../visualization/outputs/tsho_rolpa_reference_viewer_manifest_v0.1.json)
- [生成脚本](../../scripts/build_s7_cross_region_intake.py)
- [小型公开数据下载器](../../scripts/download_tsho_rolpa_open_data.py)
- [P3 参考指标提取器](../../scripts/extract_tsho_rolpa_reference_metrics.py)
- [过程变量证据提取器](../../scripts/extract_tsho_rolpa_process_evidence.py)
- [Tsho Rolpa 查看器生成器](../../visualization/render_tsho_rolpa_reference_viewer.py)
- [案例接入自动测试](../../tests/test_s7_cross_region.py)
- [过程证据自动测试](../../tests/test_s7_tsho_evidence.py)
- [Tsho Rolpa 可视化自动测试](../../tests/test_s7_tsho_visualization.py)

## 重建和下载

```powershell
python scripts/build_s7_cross_region_intake.py
python scripts/download_tsho_rolpa_open_data.py
python scripts/extract_tsho_rolpa_reference_metrics.py
python scripts/extract_tsho_rolpa_process_evidence.py
python visualization/render_tsho_rolpa_reference_viewer.py
```

默认只下载 bathymetry CSV、投影文件和 12 场景溃口流量 CSV，总量小于 10 MB。5 GB 级高分辨率 TIFF 和成组空间结果不会默认下载；本地数据进入被 Git 忽略的 `data/raw/tsho_rolpa/`。

R028 已把6,651个测深点转换为带EPSG:32645、NoData、插值距离和垂直语义的50 m相对网格预览。由于绝对垂直基准、岸线湿干掩膜、相对零点和表面DSM拼接仍未闭合，机器可读状态保持`solver_ready=false`：

- [R028 接入与门控说明](R028_Tsho_Rolpa_bathymetry_intake_v0.1.md)
- [相对bathymetry网格](tsho_rolpa_relative_bathymetry_grid_v0.1.json)
- [相对bathymetry网格预览](tsho_rolpa_relative_bathymetry_grid_v0.1.png)

## 当前不能声称

- 已把 Tsho Rolpa 完整映射到 P0–P4；当前仅完成 21 个 P0 目标的证据/缺口映射；
- 已运行 Tsho Rolpa 的本项目低成本链；
- 已完成跨区域测试；
- 公开参考模拟等于观测真值；
- Tsho Rolpa 能验证真实 GLOF 事件预测。

12 个公开场景目前只保留 `Scenario 1`—`Scenario 12`：公开机器可读元数据没有给出每个编号对应的 breach 参数，项目不会根据曲线大小反推并冒充官方映射。
