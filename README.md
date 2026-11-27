# GLOF Process Benchmark

冰碛坝冰湖灾害过程知识表示、模块化仿真、全过程可视化与多模态 Benchmark 研究工作区。

## 当前进展

- S1 过程知识与数据规范已完成；
- 已建立 P0—P4 的 50 个过程变量、10 条状态约束和 7 个候选/参考模型；
- 已建立场景 JSON Schema、合法示例和 5 类非法场景测试；
- 下一阶段是 S2：P0—P4 模拟模块、统一执行器与 provenance 记录。

## 入口

- [完整工作区导航](WORKSPACE.md)
- [研究执行计划](refine-logs/EXPERIMENT_PLAN.md)
- [当前任务跟踪表](refine-logs/EXPERIMENT_TRACKER.md)
- [S1 规范说明](artifacts/s1/README.md)
- [核心论文精读与过程矩阵](outputs/研究内容1_核心论文精读与过程矩阵_v0.1.md)

## 快速校验

```powershell
python scripts/validate_s1.py
```

当前校验结果：合法场景通过，5/5 非法场景被正确拒绝。

## 研究边界

首版聚焦“崩滑体入湖—涌浪生成与传播—坝体漫顶—坝坡侵蚀响应”的可执行过程链。项目不以自研三维流体求解器或普适坝体侵蚀理论为目标；高保真模型用于少量典型和临界场景复核。

大型 DEM、遥感、网格、仿真缓存和视频不直接提交 Git，需通过数据来源清单或下载脚本重建。
