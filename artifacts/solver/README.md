# 二维浅水传播求解器产物入口

本目录保存 R025 的求解器实现证据、Bullard 水槽开发诊断和可视化。当前结果是真实实验数据驱动的空间传播诊断，但不是自然冰湖场址验证。

## 主要入口

- [R025 方法、结果与主张边界](R025_swe2d_solver_development_v0.2.md)
- [一阶数值自检](swe2d_sanity_v0.1.json)
- [一阶 24 目标开发诊断](bullard_swe2d_diagnostic_v0.1.json)
- [二阶 24 目标开发诊断](bullard_swe2d_second_order_diagnostic_v0.2.json)
- [H45/V03 网格收敛矩阵](swe2d_convergence_v0.2.json)
- [实测—模拟过程线](bullard_h45_v03_timeseries_v0.2.png)
- [多方法振幅比较](bullard_amplitude_comparison_v0.2.png)
- [网格收敛图](swe2d_convergence_v0.2.png)

## 复现命令

```powershell
python scripts/run_swe2d_sanity.py
python scripts/run_bullard_swe2d_diagnostic.py
python scripts/run_bullard_swe2d_v0_2_diagnostic.py
python scripts/run_swe2d_convergence.py
python scripts/plot_swe2d_diagnostics.py
python -m pytest -q tests/test_shallow_water_2d.py tests/test_solver_evaluation.py
```

原始 Bullard 时序由 `scripts/download_bullard_2019_data.py` 重建，保存在 Git 忽略的 `data/raw/validation/bullard_2019/`。

