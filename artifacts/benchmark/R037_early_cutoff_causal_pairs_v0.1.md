# Legacy R037：早截止地形配对开发记录

原开发日期：2026-12-07—08；审计修订：2026-12-09。
对应主线R011，开发工作DONE；原连续G1未通过；分类一致性仅作探索性pilot。

## 目的与实现

4对development场景，pair内共享源条件、初始扰动和上游床面；地形干预只在x>=3.80m。prefix截止0.25s，未来评估至2.5s，以1mm阈值定义远场到达。紧支撑源使干预区初始扰动为0。

代码：`src/glof_pipeline/benchmark_causal_pairs.py`；测试：`tests/test_benchmark_causal_pairs.py`。

注意：模拟内存中存在轨迹，但现有导出JSON只有摘要，尚未构成公开输入包。R012需保存并核验prefix数组。

## 设计迭代与负结果

| 设计 | 结果 | 证据含义 |
|---|---|---|
| 初始对照 | smoke 0/4 | 下游差异不足以产生目标效应 |
| downstream_contrast_v2 | smoke 3/4，连续敏感性仅1/4 | 标签对网格敏感 |
| downstream_blocking_v3 | smoke 4/4；连续敏感性0/4；分类一致3/4 | 只允许探索性分类开发 |

源、prefix和求解器不变；下游地形根据开发结果调整，因此这些pair是开发设计结果，不是锁定测试集。分类一致规则在开发中采用，是对原连续门槛的替代，不声称原预注册已通过。

## 最终几何与数值摘要

| Pair | 上游床面差异 | 下游最大差异 | 保守接触下界 |
|---|---:|---:|---:|
| 01 | 0m | 0.7200m | 0.5756s |
| 02 | 0m | 0.7448m | 0.4961s |
| 03 | 0m | 0.7400m | 0.5340s |
| 04 | 0m | 0.7448m | 0.4854s |

此前表中的0.228—0.280m属于早期设计，已在此修正为最终smoke报告的geometry。实测阈值接触时间0.70—0.80s，prefix配对自由面/速率差异为机器精度量级，CFL/正水深/质量检查通过。

最终smoke峰值相对差为50.8%—68.3%，但不能据此忽略网格敏感性。

敏感性只比较三种配置：0.10m/CFL0.35、0.075m/CFL0.35、0.10m/CFL0.25。

- 连续峰值4/4均未超过敏感性误差5倍；
- Pair 01/02/04的到达/未到达对照在三种配置一致；
- Pair 03未保持一致，只能作失败诊断；
- 三种配置的一致性不等于收敛证明或自然事件验证。

## 机器结果与门禁语义

- `causal_pair_pde_smoke_initial_v0.1.json`：初始失败；
- `causal_pair_pde_smoke_downstream_contrast_v2.json` 与 `causal_pair_sensitivity_downstream_contrast_v2.json`：第二轮；
- `causal_pair_pde_smoke_v0.1.json`：最终smoke，不含完整敏感性结论；
- `causal_pair_sensitivity_v0.1.json`：审计后g1_final_pass=false，categorical_pilot_pass=true，g2_final_pass=null。

审计前JSON完整快照保存在 `archive/legacy_scope/pre_audit_20261209/`（以仓库根目录为基准）。2026-12-09只修订门禁解释字段，没有修改场景指标或重跑PDE。

## 下一步与边界

主线R012只做实际输入、去标识、呈现顺序和泄漏门禁。3对稳健分类可双向呈现以平衡位置，但独立单位仍是3对。当前pair内动态相同，不能证明动态互补；主线R013需检验源×地形交叉设计。

完整瞬时状态预测与部分观测序列任务分开：末帧有效不是自动的捷径证据。当前不得报告MLLM分数、显著性、泛化、自然事件因果结论或完整P0—P4理解。
