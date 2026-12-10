# Legacy R036：前置消融方案与修订记录

日期：2026-12-09。当前执行Run为主线R010、R012—R013。

> 2026-12-10主线修订：当前执行依据为RESEARCH_ROUTE_CURRENT.md与refine-logs/EXPERIMENT_PLAN.md（仓库根目录路径）。标签/输入有效性是调用前提；模态互补、历史必要性等按假设检验，不再要求全部成立才允许开发性模型调用。下表保留12-09修订记录。

原始v0.1已完整保存至 `../../archive/legacy_scope/pre_audit_20261209/R036_preregistered_ablation_plan_v0.1.md`。当前有效方案见 `../../refine-logs/EXPERIMENT_PLAN.md`。

## 修订性质

本修订发生在legacy R037开发结果之后、正式模型评测之前。它不是对原预注册的追溯性替换，不允许把探索性结果声称为原门槛通过。

| 原规则 | 审计结论 | 当前处理 |
|---|---|---|
| 至少70% pair的连续目标差异超过敏感性5倍 | 原R037连续目标未通过 | g1_final_pass=false；分类一致性独立记录为探索性 |
| full必须优于完整状态末帧 | 完整瞬时状态可能足够预测 | 分离完整状态与部分观测契约，仅后者检验历史增量 |
| G2通过前不得增加任何场景 | 4对不足以估计显著性，形成循环 | 允许最小开发族扩充，正式数据扩充仍在G2后 |
| 所有任务都必须需要每种模态 | 不同任务的信息需求不同 | 每个任务分别审计，删除无证据的互补主张 |
| 至少两个held-out族即可bootstrap显著性 | 两个独立族不足以支撑稳健区间 | 两族只检查方向；统计结论需更多独立单位 |
| 三任务族和过程增强设置均必做 | 再次扩大范围 | BF1核心、BF2/BF3有限诊断、增强方法条件性 |

## 保留的必要消融

full、no-bathymetry、no-dynamics、global-summary、bathymetry-mismatch、last-frame-only；time-shuffle和速度通道敏感性按契约执行。每项的what_it_tests和expected_if_component_matters已在当前实验计划逐项列明。

## 当前状态

尚未运行正式G2。3对分类一致场景只能用于开发输入门禁和任务设计，不能支持MLLM排名、显著性、泛化或时序必要性结论。
