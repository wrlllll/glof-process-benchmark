# P0—P4 阶段级验证证据包

本目录用于回答“当前全过程是否被客观事实验证”这一问题。

当前结论：软件实现与方向性检查已经存在，但阶段物理验证尚未执行，完整 P0—P4 同步现场真值不存在。参考模型输出不能替代观测事实。

## 文件

- `P0_P4_validation_evidence_matrix_v0.1.csv`：25 条现场、重建、实验、模型、合成和缺口证据；
- `R023_stagewise_validation_protocol_v0.1.md`：阶段级验证设计、对照、指标和主张边界；
- `quality_report_v0.1.json`：矩阵结构、证据等级和语义防误用检查；
- `../../scripts/build_validation_evidence_matrix.py`：质量报告一键重建入口；
- `../../tests/test_validation_evidence.py`：防止把参考模型或合成输入误标为事实的自动测试。

## 一键检查

```powershell
python scripts/build_validation_evidence_matrix.py
python -m pytest -q tests/test_validation_evidence.py
```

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
