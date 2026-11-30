# 冰湖灾害过程知识与多模态 Benchmark 研究工作区

这是本研究的统一入口。后续文献整理、过程规范、仿真代码、可视化、场景库和 Benchmark 均从这里进入。

## 当前状态

- 当前阶段：S1、S2、S3-P1、S3-P2 和 S3-P3 v0.1 已完成，S3 继续推进；
- 已完成：研究计划、核心论文精读、59 个过程变量、状态约束、模型注册表、场景 Schema和最小软件闭环；
- 自动校验：合法场景通过，5 类非法场景均被正确拒绝；
- 软件验证：P0—P4 全部可运行，27 项自动测试通过；
- 已接入首个有文献依据的低成本物理模块：P3 宽顶堰漫顶适配器；
- P3 参数包络与速度水头消融已完成，10 次运行和 7 项检查全部通过；
- 已接入 P1 Heller–Hager 近场初始涌浪适配器，并完成八项有效域检查；
- 已接入 P2 VAW 211 三维径向传播适配器，并完成五项有效域检查及坝前时序闭合；
- P1—P2—P3 已连续驱动；P0/P4 仍为 toy，尚未形成完整物理闭环；
- 下一任务：为 P4 接入避免确定性伪标签的侵蚀响应方法。

## 快速入口

### 研究方案与文献

- [工作计划与首轮文献清单](outputs/研究内容1_工作计划与首轮文献清单.md)
- [核心论文精读与过程矩阵](outputs/研究内容1_核心论文精读与过程矩阵_v0.1.md)

### 执行管理

- [完整执行计划](refine-logs/EXPERIMENT_PLAN.md)
- [当前任务跟踪表](refine-logs/EXPERIMENT_TRACKER.md)
- [研究产物清单](MANIFEST.md)

### S1 过程规范

- [S1 文件说明](artifacts/s1/README.md)
- [过程变量字典](artifacts/s1/process_variables_v0.1.csv)
- [过程状态与约束](artifacts/s1/process_states_v0.1.yaml)
- [模型注册表](artifacts/s1/model_registry_v0.1.yaml)
- [场景 JSON Schema](artifacts/s1/scenario_schema_v0.1.json)
- [合法演示场景](artifacts/s1/examples/scenario_valid_minimal.json)
- [自动校验脚本](scripts/validate_s1.py)

### S2 最小软件闭环

- [S2 完成说明](artifacts/s2/README.md)
- [流程源代码](src/glof_pipeline/)
- [端到端演示脚本](scripts/run_s2_demo.py)
- [S2 自动测试](tests/test_s2_pipeline.py)

### S3 低成本物理模块

- [S3-P3 方法、证据与适用域](artifacts/s3/README.md)
- [P3 模型注册增量](artifacts/s3/model_registry_delta_v0.1.yaml)
- [P3 物理适配器](src/glof_pipeline/physics_modules.py)
- [S3-P3 自动测试](tests/test_s3_p3_overtopping.py)
- [S3-P3 演示脚本](scripts/run_s3_p3_demo.py)
- [P1 方法三段式扫描](literature/P1_method_three_way_scan_v0.1.md)
- [S3-P1 方法、域与验证](artifacts/s3/P1_impulse_adapter_v0.1.md)
- [P1+P3 混合链演示](scripts/run_s3_p1_p3_demo.py)
- [P2 方法三段式扫描](literature/P2_method_three_way_scan_v0.1.md)
- [S3-P2 方法、域与验证](artifacts/s3/P2_radial_propagation_adapter_v0.1.md)
- [P1—P2—P3 联动演示](scripts/run_s3_p1_p2_p3_demo.py)
- [S3-P2 自动测试](tests/test_s3_p2_propagation.py)
- [P1 效果可视化面板](visualization/outputs/p1_effect_overview_v0.1.png)
- [P1 可视化底层数据](visualization/outputs/p1_effect_summary_v0.1.json)
- [P1—P2—P3 联动面板](visualization/outputs/p1_p2_p3_effect_overview_v0.1.png)
- [P1—P2—P3 联动底层数据](visualization/outputs/p1_p2_p3_effect_summary_v0.1.json)
- [P3 参数包络计划](artifacts/s3/p3_sensitivity_plan.md)
- [P3 参数包络结果](artifacts/s3/p3_sensitivity_results_v0.1.csv)
- [S3 阶段发现](artifacts/s3/findings.md)
- [实验日志](refine-logs/EXPERIMENT_LOG.md)

## 目录结构

```text
pi/
├── WORKSPACE.md          # 统一入口
├── outputs/              # 研究方案、文献笔记和阶段报告
├── refine-logs/          # 执行计划与任务跟踪
├── artifacts/s1/         # 变量、状态、Schema和模型注册表
├── literature/           # 后续结构化论文精读与证据表
├── src/                  # S2开始的流程代码和模块适配器
├── tests/                # Schema、约束、模块和回归测试
├── data/                 # 本地数据入口；大文件不提交Git
├── visualization/        # 可视化配置、渲染脚本和轻量示例
├── benchmark/            # 场景任务、数据划分和评测代码
├── scripts/              # 独立检查和维护脚本
└── MANIFEST.md           # 产物追踪
```

## 当前执行命令

```powershell
python scripts/validate_s1.py
python -m unittest discover -s tests -v
python scripts/run_s2_demo.py
python scripts/run_s3_p3_demo.py
python scripts/run_s3_p3_sensitivity.py
python scripts/run_s3_p1_p3_demo.py
python scripts/run_s3_p1_p2_p3_demo.py
python visualization/render_p1_effect.py
python visualization/render_p1_p2_p3_effect.py
```

## 工作原则

1. 首版只覆盖 P0—P4，不自研三维流体求解器；
2. 先跑通最小闭环，再接入真实物理模型；
3. 漫顶与溃口是不同标签；
4. 仿真输出必须同时保存适用域、不确定性和来源；
5. 可视化必须能追溯到底层变量，不能只是效果动画；
6. 大型原始数据、仿真缓存和视频不直接提交 Git。

## 下一步

S3 当前继续完成：

1. 接入 P4 侵蚀响应并避免确定性伪标签；
2. 对 P1—P2 的衰减、到达时间和时序闭合做参数包络及高保真反证；
3. 完成弱耦合 P0—P4 真实闭环后，再进入批量情景库。
