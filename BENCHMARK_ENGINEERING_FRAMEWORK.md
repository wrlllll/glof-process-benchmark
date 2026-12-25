> **历史快照 · 已停止维护**　以下进度和编号仅代表旧版。当前使用 mainline-v2，R012 与 R013 仅完成传播先导，R014 进行合成协议审查。正式测试集未冻结。请以[公开状态](README.md)和[运行表](refine-logs/EXPERIMENT_TRACKER.md)为准。

# Benchmark工程框架入口

研究问题和路线选择由 [当前研究主线](RESEARCH_ROUTE_CURRENT.md) 定义；执行顺序见 [路线图](PROJECT_ROADMAP.md)、[实验计划](refine-logs/EXPERIMENT_PLAN.md) 和 [编号映射](refine-logs/MAINLINE_RUN_MAP.json)。

保留分层：过程/求解器 → 场景族 → 任务契约 → 输入打包 → 开发可行性评测 → 冻结与正式诊断。R012先契约后最小样例，R013允许数据检查后的有限开发调用；G2按主张记录，不是所有消融都必须恶化的统一门槛。

当前R012已启动 [局部链契约与接口资格核查](artifacts/benchmark/R012_local_chain_task_contract_v0.1.md)。诊断以同场景上游独立、预测状态接续、正确状态辅助和自然接续为主；中间状态资格与实际输入包完成后才进入模型开发评测。

[旧框架快照](archive/legacy_scope/pre_audit_20261209/BENCHMARK_ENGINEERING_FRAMEWORK.md) 仅供历史追溯。其旧Run序列、强制时间历史门槛和强制过程增强方法已被修订。
