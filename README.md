# GLOF Process Benchmark

冰碛坝冰湖灾害过程知识表示、模块化仿真、全过程可视化与多模态 Benchmark 研究工作区。

## 当前进展

- S1 过程知识与数据规范已完成；
- S2 最小软件闭环已完成，P0—P4 可以一条命令运行；
- 已建立 P0—P4 的 59 个过程变量、10 条状态约束和 7 个候选/参考模型；
- 已建立场景 JSON Schema、合法示例和 5 类非法场景测试；
- 已实现模块替换、上游失败传播、逐阶段 provenance 和统一时间快照；
- S3-P3 v0.1 已完成：接入有文献依据的宽顶堰漫顶适配器，显式记录公式、适用域和不确定性；
- S3-P1 v0.1 已完成：接入 Heller–Hager 近场初始涌浪适配器和八项有效域检查；
- S3-P2 v0.1 已完成：接入 VAW 211 三维径向传播关系及可替换的坝前时序闭合；
- P1—P2—P3 已由物理适配器连续驱动，P0/P4 仍为 toy，当前仍是 mixed-fidelity 流程；
- 当前自动测试 27/27 通过，下一步是 P4 概率/区间型侵蚀响应。

## 入口

- [完整工作区导航](WORKSPACE.md)
- [研究执行计划](refine-logs/EXPERIMENT_PLAN.md)
- [当前任务跟踪表](refine-logs/EXPERIMENT_TRACKER.md)
- [S1 规范说明](artifacts/s1/README.md)
- [S2 最小软件闭环](artifacts/s2/README.md)
- [S3 低成本物理适配器总览](artifacts/s3/README.md)
- [S3-P1 初始涌浪适配器](artifacts/s3/P1_impulse_adapter_v0.1.md)
- [S3-P2 径向传播适配器](artifacts/s3/P2_radial_propagation_adapter_v0.1.md)
- [P1 效果可视化](visualization/outputs/p1_effect_overview_v0.1.png)
- [P1—P2—P3 联动面板](visualization/outputs/p1_p2_p3_effect_overview_v0.1.png)
- [核心论文精读与过程矩阵](outputs/研究内容1_核心论文精读与过程矩阵_v0.1.md)

## 快速校验

```powershell
python scripts/validate_s1.py
```

当前校验结果：合法场景通过，5/5 非法场景被正确拒绝。

运行 S2 端到端演示：

```powershell
python scripts/run_s2_demo.py
python scripts/run_s3_p3_demo.py
python scripts/run_s3_p1_p3_demo.py
python scripts/run_s3_p1_p2_p3_demo.py
python visualization/render_p1_effect.py
python visualization/render_p1_p2_p3_effect.py
```

## 研究边界

首版聚焦“崩滑体入湖—涌浪生成与传播—坝体漫顶—坝坡侵蚀响应”的可执行过程链。项目不以自研三维流体求解器或普适坝体侵蚀理论为目标；高保真模型用于少量典型和临界场景复核。

大型 DEM、遥感、网格、仿真缓存和视频不直接提交 Git，需通过数据来源清单或下载脚本重建。
