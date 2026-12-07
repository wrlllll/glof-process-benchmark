# 二维浅水传播求解器产物入口

本目录保存 R025 的求解器实现证据、Bullard 水槽开发诊断和可视化。当前结果是真实实验数据驱动的空间传播诊断，但不是自然冰湖场址验证。

## 主要入口

- [R025 方法、结果与主张边界](R025_swe2d_solver_development_v0.2.md)
- [一阶数值自检](swe2d_sanity_v0.1.json)
- [一阶 24 目标开发诊断](bullard_swe2d_diagnostic_v0.1.json)
- [二阶 24 目标开发诊断](bullard_swe2d_second_order_diagnostic_v0.2.json)
- [R026 全41次锁定评测报告](R026_locked_all41_evaluation_v0.2.md)
- [全41次机器可读结果](bullard_swe2d_locked_all41_v0.2.json)
- [全41次评测总览图](bullard_all41_locked_overview_v0.2.png)
- [R027 带地形静水保持求解器](R027_topographic_well_balanced_swe2d_v0.3.md)
- [v0.3 地形数值自检](topographic_swe2d_sanity_v0.3.json)
- [v0.3 二维网格场面板](topographic_swe2d_sanity_v0.3.png)
- [v0.3 可播放二维网格场](topographic_swe2d_viewer_v0.3.html)
- [R029 二阶静水保持地形求解器](R029_second_order_topographic_swe2d_v0.4.md)
- [v0.4 二阶数值自检](topographic_swe2d_second_order_sanity_v0.4.json)
- [v0.4 一阶—二阶场对比](topographic_swe2d_second_order_comparison_v0.4.png)
- [R030 可评测时空场数据契约](R030_spatiotemporal_field_bundle_v0.1.md)
- [R030 时空场 manifest](field_bundle_v0.1/synthetic_topographic_wave_v0_1_manifest.json)
- [R030 六时刻固定色标场](field_bundle_v0.1/synthetic_topographic_wave_v0_1_frame_strip.png)
- [R030 派生空间指标诊断图](field_bundle_v0.1/synthetic_topographic_wave_v0_1_quicklook.png)
- [R034 训练地形扩充与原始栅格遮蔽](R034_training_expansion_and_raster_masking_v0.2.md)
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
python scripts/run_bullard_swe2d_locked_evaluation.py
python scripts/plot_locked_solver_evaluation.py
python scripts/run_topographic_swe2d_sanity.py
python scripts/run_topographic_swe2d_v0_4_sanity.py
python scripts/build_spatiotemporal_field_bundle_v0_1.py
python -m pytest -q tests/test_shallow_water_2d.py tests/test_solver_evaluation.py
```

原始 Bullard 时序由 `scripts/download_bullard_2019_data.py` 重建，保存在 Git 忽略的 `data/raw/validation/bullard_2019/`。

