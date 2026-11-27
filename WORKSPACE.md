# 冰湖灾害过程知识与多模态 Benchmark 研究工作区

这是本研究的统一入口。后续文献整理、过程规范、仿真代码、可视化、场景库和 Benchmark 均从这里进入。

## 当前状态

- 当前阶段：S1、S2 已完成，准备进入 S3；
- 已完成：研究计划、核心论文精读、50 个过程变量、状态约束、模型注册表、场景 Schema和最小软件闭环；
- 自动校验：合法场景通过，5 类非法场景均被正确拒绝；
- 软件验证：P0—P4 全部可运行，4 项自动测试通过；
- 下一任务：接入首个有文献依据的低成本物理模块，优先处理 P3 漫顶计算。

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
```

## 工作原则

1. 首版只覆盖 P0—P4，不自研三维流体求解器；
2. 先跑通最小闭环，再接入真实物理模型；
3. 漫顶与溃口是不同标签；
4. 仿真输出必须同时保存适用域、不确定性和来源；
5. 可视化必须能追溯到底层变量，不能只是效果动画；
6. 大型原始数据、仿真缓存和视频不直接提交 Git。

## 下一步

进入 S3，依次完成：

1. 精读并冻结 P3 漫顶模块的公式、变量和适用域；
2. 实现真实 P3 适配器；
3. 使用人工坝前过程线进行单元测试；
4. 与 P3 toy 模块比较状态、峰值流量、体积和历时；
5. 保持其他模块接口不变，验证模型可替换性；
6. 再依次接入 P1、P2 和 P4 的低成本方法。
