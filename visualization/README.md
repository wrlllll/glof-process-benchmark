# Visualization

存放统一时空快照规范、PyVista/VTK 可视化代码、ParaView 配置和轻量演示产物。大型渲染视频不直接提交 Git。

## P0–P1 参数化质量体入湖原型

运行：

```powershell
python visualization/render_mass_entry_visual_prototype.py
```

输出：

- `visualization/outputs/p0_p1_mass_entry_visual_prototype_v0.1.html`：可调体积、速度、入湖角度和动量传递系数的内嵌动画；
- `frontend/research-dashboard/src/content/assets/mass-entry-viewer.html`：研究展示前端使用的同步副本。

该原型只展示规定轨迹、浸没比例、排开体积和动量传递代理，尚未把动态占据体积或守恒源项写入 SWE2D，不用于定量涌浪预测。

## P1 初始涌浪效果面板

运行：

```powershell
python visualization/render_p1_effect.py
```

输出：

- `visualization/outputs/p1_effect_overview_v0.1.png`：近场输出、空间边界和八项适用域；
- `visualization/outputs/p1_effect_summary_v0.1.json`：图中全部定量值及展示语义。

图中的正弦曲线只使用 `a_M` 和 `T_M` 帮助阅读，不是 P1 求解出的自由液面时序，不能作为坝前过程线或 P2 边界条件。

## P1—P2—P3 联动面板

运行：

```powershell
python visualization/render_p1_p2_p3_effect.py
```

输出：

- `visualization/outputs/p1_p2_p3_effect_overview_v0.1.png`：沿程波高衰减、坝前水位/速度与漫顶流量；
- `visualization/outputs/p1_p2_p3_effect_summary_v0.1.json`：P1—P3 全部底层输出及绘图数据。

该面板将 VAW 211 的标量传播结果与 solitary-wave 时序闭合分开说明；二者均不是湖盆 CFD 或实测水位记录。

## R014—R016 全过程反事实查看器

运行：

```powershell
python visualization/render_s4_counterfactual_process.py
```

输出：

- `visualization/outputs/s4_counterfactual_process_viewer_v0.1.html`：带播放、滑块、双场景过程坐标三维视图、四组过程线和动态状态图的离线查看器；
- `visualization/outputs/s4_counterfactual_process_overview_v0.1.png`：峰值帧静态科学面板；
- `visualization/outputs/s4_counterfactual_process_viewer_preview_v0.1.png`：Edge 实际渲染预览；
- `visualization/outputs/s4_counterfactual_frame_manifest_v0.1.json`：191 个原生时间帧及 provenance catalog。

三维视图只表达源点、过程路径、湖面、坝顶和坝前状态，不是 DEM/CFD 自由液面。二维曲线直接绑定 P2 水位/速度、P3 流量和 P4 侵蚀原始序列；详细验收见 `artifacts/s4/R014_R016_visualization_v0.1.md`。

## Tsho Rolpa 真实测深与参考模拟预览

运行：

```powershell
python visualization/render_tsho_rolpa_reference_viewer.py
```

输出：

- `visualization/outputs/tsho_rolpa_reference_viewer_v0.1.html`：12 情景、564 帧的离线动态查看器；
- `visualization/outputs/tsho_rolpa_reference_overview_v0.1.png`：测深点云、过程线和峰值关系面板；
- `visualization/outputs/tsho_rolpa_reference_viewer_manifest_v0.1.json`：来源、数据绑定、完整指标和质量检查。

该查看器是实测静态 bathymetry＋公开 P3 参考模型过程线的跨区域预览，不是本项目已经完成的 Tsho Rolpa P0—P4 现场仿真。
