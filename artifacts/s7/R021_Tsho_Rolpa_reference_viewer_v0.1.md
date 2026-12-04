# R021 Tsho Rolpa 真实测深与参考模拟查看器 v0.1

## 1. 当前完成了什么

本查看器将两类已核验的 Tsho Rolpa 公开数据放进同一个离线交互界面：

1. 2019 年船载超声测深点，共 6,651 点，水平坐标为 EPSG:32645；
2. 12 组公开溃口参考模拟过程线，每组包含 5,999 个时刻的溃口水深和流量。

界面支持情景切换、时间轴拖动、自动播放、播放速度调整，并同步显示：

- 当前流量、水深和累计出流体积；
- 完整序列计算得到的峰值与积分指标；
- bathymetry 平面点云；
- 当前情景流量/水深过程线；
- 12 情景最大水深—峰值流量关系；
- P0—P4 在当前数据中的真实覆盖状态；
- 证据准备度、缺口和不能声称的结论。

## 2. 数据和帧

| 项目 | 原始规模 | 查看器规模 | 处理 |
|---|---:|---:|---|
| bathymetry | 6,651 点 | 1,333 点 | 固定步长显示抽样，并强制保留最高/最低相对值点 |
| 时间轴 | 5,999 点/情景 | 564 帧/情景 | 公共步长抽样，并强制保留 12 情景全部流量和水深峰值时刻 |
| 情景 | 12 | 12 | 不删除、不重命名、不猜测参数 |

显示抽样只用于控制离线 HTML 大小。峰值、峰值时刻、积分体积和历时均使用完整 5,999 点序列计算。

## 3. 这是不是完整 Tsho Rolpa 仿真

不是。当前准确语义是：

`reference_data_driven_cross_region_preview_not_completed_local_p0_p4_run`

各阶段覆盖如下：

| 阶段 | 当前状态 | 查看器展示内容 |
|---|---|---|
| P0 | `partial_field_evidence` | 2019 实测 bathymetry 和历史湖坝证据 |
| P1 | `not_available` | 没有现场观测或本项目求解的入湖体—初始涌浪 |
| P2 | `not_available` | 当前下载子集没有湖内传播时变空间场 |
| P3 | `published_reference_model_output` | 12 组经验溃口＋二维浅水参考水深/流量过程线 |
| P4 | `not_available` | 公开 CSV 没有坝坡侵蚀时序 |

因此，页面不能被描述为“本项目已经完成 Tsho Rolpa P0—P4 现场仿真”，也不能把参考过程线描述为观测洪水。

## 4. 空间图的含义

bathymetry 地图使用 CSV 中的 `East`、`North` 和 `Elev(m)`：

- 平面坐标按 EPSG:32645 显示；
- 颜色表达 `Elev(m)` 相对字段；
- 由于绝对垂直基准尚未闭合，不将颜色值解释为绝对海拔；
- 没有公开时变自由液面数据，因此地图不会播放虚构的二维洪水波前。

## 5. 情景语义

情景保留原始的 `Scenario 1`—`Scenario 12`。公开机器可读元数据仍没有提供编号—溃口参数表，所以：

- 不根据峰值大小猜测 breach 深度、宽度或历时；
- 选择框只显示来源编号；
- 峰值关系图只用于比较公开结果，不解释成参数敏感性归因。

## 6. 自动质量检查

8 项检查全部通过：

- bathymetry SHA-256 与预置值匹配；
- 流量 CSV SHA-256 与预置值匹配；
- 12 个情景完整；
- 12 情景共享同一显示时间轴；
- 全部流量和水深峰值在抽样后仍保留；
- 参数映射保持 unresolved；
- 页面未标为观测事件；
- 页面未标为本项目完整 P0—P4 运行。

另外新增 4 项自动测试，覆盖数据契约、哈希拒绝、峰值保留、阶段语义和输出文件。

## 7. 文件入口

- `visualization/outputs/tsho_rolpa_reference_viewer_v0.1.html`：离线动态查看器；
- `visualization/outputs/tsho_rolpa_reference_overview_v0.1.png`：静态科学面板；
- `visualization/outputs/tsho_rolpa_reference_viewer_manifest_v0.1.json`：数据绑定、来源、帧、指标和质量检查；
- `visualization/render_tsho_rolpa_reference_viewer.py`：一键生成入口；
- `src/glof_pipeline/tsho_visualization.py`：解析、抽样、渲染和审计实现；
- `tests/test_s7_tsho_visualization.py`：自动测试。

## 8. 重建

```powershell
python scripts/download_tsho_rolpa_open_data.py
python visualization/render_tsho_rolpa_reference_viewer.py
python -m pytest tests/test_s7_tsho_visualization.py -q
```

生成结果为 12 个情景、6,651 个原始测深点、5,999 个原始时刻、564 个显示帧，质量检查全部通过。

## 9. 下一步

若要升级为与 Palcacocha 类原型相同的 P0—P4 仿真，需要继续：

1. 获取并检查高分辨率湖床和表面栅格；
2. 闭合绝对垂直基准和 2019 湖面—面积—库容关系；
3. 预注册不查看 held-out 输出的入湖体触发场景；
4. 运行 P1、P2 和 P4，而不是用参考 P3 曲线替代这些阶段；
5. 将本项目输出与公开参考结果进行模型—模型对照，并保留迁移失败类型。
