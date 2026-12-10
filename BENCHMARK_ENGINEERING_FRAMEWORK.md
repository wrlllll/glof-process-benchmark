# Benchmark工程框架入口

研究问题和路线选择由 [当前研究主线](RESEARCH_ROUTE_CURRENT.md) 定义；执行顺序见 [路线图](PROJECT_ROADMAP.md)、[实验计划](refine-logs/EXPERIMENT_PLAN.md) 和 [编号映射](refine-logs/MAINLINE_RUN_MAP.json)。

保留分层：过程/求解器 → 场景族 → 任务契约 → 输入打包 → 开发可行性评测 → 冻结与正式诊断。R012先契约后最小样例，R013允许数据检查后的有限开发调用；G2按主张记录，不是所有消融都必须恶化的统一门槛。

[旧框架快照](archive/legacy_scope/pre_audit_20261209/BENCHMARK_ENGINEERING_FRAMEWORK.md) 仅供历史追溯。其旧Run序列、强制时间历史门槛和强制过程增强方法已被修订。
