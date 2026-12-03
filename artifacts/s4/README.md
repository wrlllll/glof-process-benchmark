# S4：全过程同步可视化

S4 完成 R014—R016：把 R013 的基线—湖面降低反事实对转换为统一的三维过程场景、二维诊断曲线、P0—P4 状态图和逐帧 provenance。

主要入口：

- [R014—R016 方法与验收说明](R014_R016_visualization_v0.1.md)
- [静态全过程面板](../../visualization/outputs/s4_counterfactual_process_overview_v0.1.png)
- [交互式全过程查看器](../../visualization/outputs/s4_counterfactual_process_viewer_v0.1.html)
- [交互查看器预览](../../visualization/outputs/s4_counterfactual_process_viewer_preview_v0.1.png)
- [191 帧机器可读清单](../../visualization/outputs/s4_counterfactual_frame_manifest_v0.1.json)
- [生成脚本](../../visualization/render_s4_counterfactual_process.py)
- [自动测试](../../tests/test_s4_visualization.py)

运行命令：

```powershell
python visualization/render_s4_counterfactual_process.py
```

三维部分是过程坐标示意，不是 DEM 网格或 CFD 自由液面。P2 水位/速度、P3 流量和 P4 侵蚀曲线均来自已执行场景的原始时间序列；交互查看器不需要外部网络依赖。
