# P0—P4 阶段级验证证据包

本目录用于回答“当前全过程是否被客观事实验证”这一问题。

当前结论：P1—P3 独立阶段数值评测已经执行，P4 已形成独立过程案例但因同步水力和材料观测缺失而不可数值评分；完整 P0—P4 同步现场真值仍不存在。参考模型输出不能替代观测事实。

## 文件

- `P0_P4_validation_evidence_matrix_v0.1.csv`：25 条现场、重建、实验、模型、合成和缺口证据；
- `R023_stagewise_validation_protocol_v0.1.md`：阶段级验证设计、对照、指标和主张边界；
- `quality_report_v0.1.json`：矩阵结构、证据等级和语义防误用检查；
- `R024_independent_stage_evaluation_v0.1.md`：355 条独立案例、阶段误差和求解器开发门槛；
- `stage_evaluation_index_v0.1.json`：P1—P4 统一机器可读结果索引；
- `stage_evaluation_cases_v0.1.json`：98 条 Darvenne 2024 P1 外部实验案例；
- `p2_stage_evaluation_cases_v0.1.json`：41 次 Bullard 2019 实验 × P2—P7 探头的 246 条传播案例；
- `p3_stage_evaluation_cases_v0.1.json`：7 条 Dabral 2014 宽顶堰组件案例；
- `p4_stage_evaluation_cases_v0.1.json`：4 条 Balmforth 2008 多次越顶过程案例；
- `p1_darvenne_2024_results_v0.1.*`、`p2_bullard_2019_results_v0.1.*`、`p3_dabral_2014_results_v0.1.*`：逐案例数值结果；
- `p4_balmforth_2008_coverage_v0.1.json`：P4 观测输入缺口与 0% 数值覆盖率；
- `../../scripts/build_validation_evidence_matrix.py`：质量报告一键重建入口；
- `../../scripts/build_stage_evaluation*.py`：P1—P4 案例、结果和统一索引重建入口；
- `../../tests/test_*stage_evaluation*.py`：真值角色、防泄漏、哈希、公式和开发门槛自动测试。

## 一键检查

```powershell
python scripts/build_validation_evidence_matrix.py
python scripts/build_stage_evaluation_cases.py
python scripts/build_p2_stage_evaluation_cases.py
python scripts/build_p3_p4_stage_evaluation_cases.py
python scripts/build_stage_evaluation_index.py
python -m pytest -q tests/test_validation_evidence.py
```

## R024 数值摘要

| 阶段 | 案例 | 当前可数值评分 | 主要结果 |
|---|---:|---:|---|
| P1 | 98 | 98 | MAPE 44.10%，R² 0.767；完整标定域内仅 7 条 |
| P2 | 246 | 246 | MAPE 47.43%，R² -0.550；径向律随距离系统低估 |
| P3 | 7 | 7 | MAPE 8.87%，R² 0.818；仅为稳态组件验证 |
| P4 | 4 | 0 | 实验结果可用，但同步水力与完整材料参数缺失 |

统一评测门槛已经允许开始 P2 二维空间传播求解器；这不是自然湖泊全过程验证完成的声明。

## 证据等级

| 等级 | 含义 | 在验证中的作用 |
|---|---|---|
| A1 | 直接现场测量 | 输入或目标变量的主要现场证据 |
| A2 | 事后事件重建 | 带反演和解释不确定性的现场约束 |
| B | 受控物理实验 | 阶段机理和响应关系验证 |
| C | 独立或既有模型输出 | 模型间比较，不作为事实真值 |
| D | 合成或主观假设 | 软件、方向性和场景测试 |
| X | 明确证据缺口 | 阻止过强物理主张 |

等级表示证据角色，不是简单的质量排名。A2 可能存在较大反演不确定性，B 可能存在尺度迁移问题，C 只能说明模型差异。
