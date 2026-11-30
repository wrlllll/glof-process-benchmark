# Visualization

存放统一时空快照规范、PyVista/VTK 可视化代码、ParaView 配置和轻量演示产物。大型渲染视频不直接提交 Git。

## P1 初始涌浪效果面板

运行：

```powershell
python visualization/render_p1_effect.py
```

输出：

- `visualization/outputs/p1_effect_overview_v0.1.png`：近场输出、空间边界和八项适用域；
- `visualization/outputs/p1_effect_summary_v0.1.json`：图中全部定量值及展示语义。

图中的正弦曲线只使用 `a_M` 和 `T_M` 帮助阅读，不是 P1 求解出的自由液面时序，不能作为坝前过程线或 P2 边界条件。
