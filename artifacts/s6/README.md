# S6 / R020 高保真抽样复核包

本目录已经完成 R020 的前置工程，但没有完成高保真复核本身。

当前状态：`IN_PROGRESS_BLOCKED_ON_REAL_INPUTS_AND_EXTERNAL_RUNS`。

## 已完成

- 从 S5 选择 9 个审计案例：5 个 mandatory、4 个 extended；
- 覆盖中央典型漫顶、明确不漫顶控制、最大强迫侵蚀和三个体积层的临界两侧；
- 每个案例物化独立场景输入和求解器请求；
- 冻结求解器中立的高保真结果 JSON Schema；
- 实现外部提交校验与低成本参考结果自动比较；
- 显式检查外部求解器运行前的数据准备度；
- 10 项包完整性检查全部通过，未伪造任何外部运行结果。

## 当前阻塞

9/9 案例都存在以下问题，因此 0 个案例可直接提交外部高保真求解器：

- 引用的 toy DEM 文件不存在；
- bathymetry 为空；
- 垂直基准是 `unspecified_toy`；
- 触发体几何和运动参数是合成假设；
- 坝料参数来自类比假设，不是场址观测。

这些是物理输入阻塞，不是代码错误。补齐前运行高保真软件只会把假设放大成更精细的图像。

## 文件

- [方法、选样和求解器映射](R020_high_fidelity_audit_protocol_v0.1.md)
- [9 案例机器可读清单](high_fidelity_audit_cases_v0.1.json)
- [外部结果 Schema](high_fidelity_submission_schema_v0.1.json)
- [HF_A01 提交模板](submission_template_HF_A01.json)
- [准备度与包质量报告](quality_report_v0.1.json)
- `cases/HF_*/scenario_input.json`：精确场景输入；
- `cases/HF_*/solver_request.json`：运行前缺口和要求；
- [构建脚本](../../scripts/build_s6_high_fidelity_audit.py)
- [外部提交评测器](../../scripts/evaluate_high_fidelity_submission.py)
- [自动测试](../../tests/test_s6_high_fidelity_audit.py)

重建：

```powershell
python scripts/build_s6_high_fidelity_audit.py
```

收到真实外部求解器结果后评测：

```powershell
python scripts/evaluate_high_fidelity_submission.py path/to/submission.json
```

模板只说明交换格式。只有将 `submission_kind` 改为 `result`、补齐真实版本/哈希/输出并通过校验后，结果才进入比较。
