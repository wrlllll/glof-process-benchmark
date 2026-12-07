# 新会话交接：GLOF Process Benchmark

更新时间：2026-12-07

这是一份面向下一次开发会话的最小完整上下文。开始工作前先读本文件，再按需读取链接文档；不要重新从全部历史对话推导研究路线。

## 1. 仓库与当前状态

- 本地仓库：`G:\Codex\glof-process-benchmark`
- GitHub：<https://github.com/wrlllll/glof-process-benchmark>
- 分支：`main`
- 最近功能提交：`8880e97 feat: add visible mass-entry prototype`
- 最近总结提交：`ead8384 docs: summarize current research work`
- 最近构建提交：`32773c5 chore: refresh dashboard snapshot`
- 自动测试：`192 passed`
- 本轮交接前工作区应保持干净。

快速检查：

```powershell
cd G:\Codex\glof-process-benchmark
git status --short
python -m pytest -q
```

## 2. 用户与研究定位

用户是计算机专业博士生，希望重心放在：

1. 多模态 Benchmark；
2. 多模态大模型的过程理解评测与诊断；
3. 必要但不过度扩张的物理过程底座。

本项目不是以自研三维颗粒—水体 CFD、完整水沙耦合溃坝或自然场址工程预测为目标。

术语偏好：使用“质量体”“崩滑质量体”或“入湖质量体”，避免把 `mass movement` 直译为生硬的“质量运动”。

## 3. 最新范围决定：必须按此收敛

原来的六层：

```text
过程知识表示
    ↓
模块化多保真仿真
    ↓
约束驱动的场景构建
    ↓
统一时空可视化
    ↓
多模态 Benchmark
    ↓
多模态模型评测与诊断
```

现在只把它视为**系统架构和数据生命周期**，不能再解释成六个都要独立做深的研究任务。

论文主线收缩为三项：

```text
研究内容一：P0—P4可执行过程知识与多保真仿真底座
        ↓
研究内容二：过程约束的多模态场景与Benchmark
        ↓
研究内容三：多模态模型的过程理解评测与诊断
```

对应关系：

- 过程知识表示＋必要的多保真仿真，归入研究内容一；
- 场景构建＋统一时空表示＋任务协议，归入研究内容二；
- 模型评测＋模态消融＋捷径检测＋P0—P4错误归因，归入研究内容三；
- 前端只是观察和展示工具，不是独立论文贡献；
- 三维 CFD 只考虑外部或公开结果的少量复核，不自研为主线。

建议后续精力分配：

- 约25%：补齐关键物理连接并冻结P0—P4；
- 约40%：正式Benchmark与任务设计；
- 约35%：多模态模型评测与诊断。

## 4. P0—P4与三项研究内容的关系

P0—P4是领域过程轴，回答“灾害如何发生”：

```text
P0 场景与入湖边界
 ↓
P1 质量体入湖与初始涌浪
 ↓
P2 湖内传播与坝前响应
 ↓
P3 坝顶漫顶
 ↓
P4 坝料侵蚀响应
```

三项研究内容是方法轴，回答“如何把这个过程变成可表示、可计算和可评测的计算机研究对象”。

最直接的关系是：

- 研究内容一定义并运行P0—P4；
- 研究内容二改变P0输入并把P0—P4状态转成多模态任务；
- 研究内容三诊断模型在哪个P0—P4阶段发生理解错误。

## 5. 当前已完成且直接保留的工作

### 5.1 过程知识与软件底座

- 67个P0—P4过程变量；
- 10条状态与逻辑约束；
- 7个候选/参考模型；
- Scenario JSON Schema；
- 统一模块接口、替换、失败传播、适用域、不确定性和provenance；
- 合法场景通过，5/5类非法场景被拒绝。

入口：

- `artifacts/s1/`
- `src/glof_pipeline/base.py`
- `src/glof_pipeline/executor.py`
- `src/glof_pipeline/physics_modules.py`

### 5.2 低成本P1—P4链

- P1：Heller–Hager近场经验适配器；
- P2：VAW径向衰减＋时序闭合；
- P3：宽顶堰漫顶；
- P4：超临界剪应力累计侵蚀筛选；
- 湖面降低5 m反事实通过13/13项最小性与方向性检查。

正确定位：低保真基线、快速筛选器和多保真对照，不是自然真值。

### 5.3 SWE2D

- `src/glof_pipeline/shallow_water_2d.py`：平底湿床一/二阶求解；
- `src/glof_pipeline/topographic_shallow_water_2d.py`：固定地形、湿床、well-balanced、hydrostatic reconstruction和二阶MUSCL–SSPRK2；
- Bullard全部41次、246目标冻结评测：MAPE 24.56%、MAE 0.03997 m、R² 0.545、峰值时刻MAE 0.305 s；
- 合成地形静水保持和时空场输出已经完成；
- 当前求解器明确是wet-only，moving bathymetry仍在范围外。

入口：

- `artifacts/solver/README.md`
- `artifacts/solver/R025_swe2d_solver_development_v0.2.md`
- `artifacts/solver/R029_second_order_topographic_swe2d_v0.4.md`
- `tests/test_topographic_shallow_water_2d.py`

### 5.4 场景、Benchmark与审计

- 18个分层场景；
- 3/3漫顶边界搜索成功；
- Benchmark v0.1：3个任务、51条样本、18张输入卡；
- spatial v0.1/v0.2、轨迹族隔离、模态消融和原始栅格遮蔽已完成；
- 已发现末帧捷径：动态遮蔽显著恶化，但只保留末帧和遮蔽bathymetry几乎不恶化。

正确解释：发现捷径是有效负结果，下一版必须重构任务，不能继续在旧任务上堆模型分数。

### 5.5 前端与查看器

启动：

```powershell
python scripts/serve_research_dashboard.py
```

访问：`http://127.0.0.1:4173/`

当前四个查看器：

1. 质量体入湖运动学原型；
2. 191帧P0—P4弱耦合全过程；
3. 31帧二维地形SWE2D场；
4. 564帧Tsho Rolpa参考数据。

前端文件：`frontend/research-dashboard/`。

## 6. 当前唯一优先补齐的物理断点

目前质量体查看器只是参数化运动学动画：

- 沿预设轨迹移动；
- 计算浸没比例、排水量和动量代理；
- 画出的波纹不是SWE2D求解结果；
- 没有将动态占据体积写入守恒方程。

当前关键断点：

```text
参数化移动质量体
        × 尚未连接
地形SWE2D自由水面和速度场
```

下一阶段只补这一项：

```text
质量体厚度/占据场 Hs(x,y,t)
        ↓
规定轨迹与速度的一向耦合
        ↓
经推导和验证的移动床面或守恒源项接口
        ↓
SWE2D真实产生并传播涌浪
        ↓
输出eta/u/v、波前、探针和守恒诊断
```

第一版范围：

- 合成、全湿二维湖盆；
- 参数化质量体；
- 质量体轨迹预设，水体不反作用于质量体；
- 不做颗粒流；
- 不做三维CFD；
- 不做真实场址预测；
- 不同步深化P3/P4。

重要：不要直接猜测移动床面源项。先明确状态变量、连续方程、底床运动和体积守恒之间的关系，避免同时使用动态床面和体积源而重复排水。设计文档必须先于大规模实现。

## 7. 下一会话的第一项具体任务

建议创建R035：**参数化移动质量体—SWE2D一向耦合最小原型**。

以下R035文档、模块、脚本和测试路径均为建议的新文件，当前尚未创建。

按以下顺序推进：

### A. 设计冻结

先新增：

`artifacts/solver/R035_parameterized_mass_swe2d_coupling_v0.1.md`

文档至少明确：

1. 质量体二维厚度场及体积归一化；
2. 轨迹、速度、宽度、长度和浸没函数；
3. 动态床面方案与显式质量/动量源项方案的比较；
4. 选定方案的守恒推导和离散位置；
5. 与现有`TopographicShallowWater2DSolver`的最小接口；
6. 适用域、非目标和数值风险；
7. 验收测试。

### B. 最小实现

优先新增独立模块，而不是立即破坏稳定求解器，例如：

- `src/glof_pipeline/moving_mass.py`
- `src/glof_pipeline/moving_bottom_shallow_water_2d.py`，或经设计后确定的等价名称；
- `scripts/run_parameterized_mass_swe2d_v0_1.py`
- `tests/test_moving_mass.py`
- `tests/test_moving_mass_swe2d.py`

### C. 最低验收条件

- 厚度场空间积分与指定质量体体积一致；
- 平移/形变过程不产生无解释的体积漂移；
- 静止质量体和匹配静水初态不产生明显伪波；
- 移动/入水质量体能由求解器产生非零自由水面和速度响应；
- 时间步、正水深和质量残差被记录；
- 网格与时间步敏感性至少做一轮；
- 输出可生成离线HTML或现有前端可嵌入的帧数据；
- 页面明确标注“一向参数化耦合，不是颗粒—水体全耦合CFD”。

完成R035并通过有限公开/理想案例验证后，应冻结P0—P4物理底座并转向正式Benchmark。

## 8. 明确冻结或停止扩张的内容

除非R035或Benchmark出现直接依赖，不要继续：

- 增加新的P1/P3/P4经验公式；
- 开发完整坝体侵蚀和溃口演化；
- 自研三维颗粒—水体CFD；
- 扩展高保真审计案例数量；
- 扩展更多真实湖泊；
- 深化Tsho Rolpa工程化求解；
- 开发游戏级水面、水花或颗粒渲染；
- 美化前端而没有新的研究数据；
- 在已知有末帧捷径的旧Benchmark上大规模跑模型。

以下工作保留但降级：

- P1—P4弱耦合链：低保真基线；
- 191帧查看器：流程和时序原型；
- 当前质量体动画：交互和数据契约原型；
- Tsho Rolpa：test-only数据接入案例；
- 高保真契约：未来外部结果接口；
- 当前spatial Benchmark：pilot和捷径审计证据。

## 9. 科学边界：下一会话不得误写

- 当前没有模拟真实的质量体—水体耦合入湖过程；
- 当前质量体动画不是数值流体结果；
- P0—P4弱耦合查看器不是全耦合CFD；
- 地形SWE2D是真实二维网格求解，但主要是合成地形/已知水槽评测；
- Tsho Rolpa的垂直基准等条件未闭合，`solver_ready=false`；
- 目前没有完整P0—P4同步现场真值；
- P4的`breach_formed=null`不能改写为“已形成溃口”或“没有风险”；
- Benchmark v0.1和spatial v0.2仍是pilot，不足以支持最终多模态模型性能主张。

## 10. 关键文档阅读顺序

新会话不需要一次性读取全部仓库。建议依次阅读：

1. `HANDOFF.md`：当前决定和下一步；
2. `CURRENT_WORK_SUMMARY.md`：已有工作的完整总览；
3. `RESEARCH_ROUTE_CURRENT.md`：研究路线背景；
4. `src/glof_pipeline/topographic_shallow_water_2d.py`：当前目标求解器；
5. `tests/test_topographic_shallow_water_2d.py`：现有数值约束；
6. `artifacts/solver/R029_second_order_topographic_swe2d_v0.4.md`：求解器边界；
7. `visualization/render_mass_entry_visual_prototype.py`：当前仅运动学的质量体原型。

只有在实现需要时再读取其他文档。

## 11. 常用命令

完整测试：

```powershell
python -m pytest -q
```

地形SWE2D自检：

```powershell
python scripts/run_topographic_swe2d_v0_4_sanity.py
```

重新生成当前质量体运动学查看器：

```powershell
python visualization/render_mass_entry_visual_prototype.py
```

构建前端：

```powershell
python scripts/serve_research_dashboard.py --build-only
```

启动前端：

```powershell
python scripts/serve_research_dashboard.py
```

## 12. 给新会话的建议开场指令

可以直接向新会话发送：

> 请先完整阅读仓库根目录的HANDOFF.md，并按其中的收敛范围继续。不要扩张P3/P4、真实案例、前端美化或三维CFD。先检查工作区和现有TopographicShallowWater2DSolver，然后完成R035参数化移动质量体—SWE2D一向耦合的设计冻结；在守恒形式、状态变量和验收测试明确后，再开始最小实现。保持科学边界，运行测试，更新文档并同步GitHub。

## 13. 最终共识

已有工作不是整体推翻，而是需要重新分类：核心保留、支撑保留、原型冻结、少量替换、停止扩张。

下一阶段的唯一物理目标是：

> 将参数化移动质量体以经过推导和验证的方式接入SWE2D，使涌浪由求解器产生，而不是由动画代理；完成后冻结P0—P4底座，转向Benchmark和多模态模型诊断。

