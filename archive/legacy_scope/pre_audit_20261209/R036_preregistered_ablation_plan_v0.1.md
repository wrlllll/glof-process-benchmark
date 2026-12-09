# R036：正式 Benchmark 前置消融计划 v0.1

日期：2026-12-07
状态：PRE-REGISTERED，等待 R037 因果配对 pilot 通过后实施

## 1. 待检验主张

1. **静态地形不可替代**：源区和早期动态相同或近似相同、仅下游 bathymetry 不同的场景应产生不同未来结果；
2. **时间历史不可替代**：完整早期序列应优于仅使用 prefix 末帧；
3. **地形与动态互补**：full input 应同时优于 bathymetry-only 和 dynamics-only；
4. **性能不是场景标识或全局幅值捷径**：元数据、全局摘要、源区几何和渲染模板不能接近 full input。

当前 array 和 PNG 是同一物理场的两种表示，只能称为多表示输入。只有文本加入不可从图像恢复的源条件、证据角色或适用域信息后，才能主张图像—文本互补。

## 2. Component Ablations

| # | Name | What It Tests | Expected If Matters | Priority |
|---|---|---|---|---:|
| 1 | `full_vs_no_bathymetry` | 下游地形是否真正必要 | 去除 bathymetry 后，远场峰值、到达时间和配对排序稳定恶化 | 1 |
| 2 | `full_vs_last_frame_only` | 是否需要时间历史 | 只保留末帧显著劣于完整早期序列 | 1 |
| 3 | `full_vs_no_dynamics` | 早期动态是否必要 | 只有 bathymetry 时接近常数或弱基线 | 1 |
| 4 | `matched_pair_swap` | 模型是否对受控地形干预敏感 | 交换配对 bathymetry 后预测随正确地形改变，无地形模型无法区分 | 1 |
| 5 | `global_summary_baseline` | 是否仍可依赖幅值、最大速度等全局捷径 | 明显弱于完整空间输入 | 1 |
| 6 | `time_shuffle` | 利用的是时序方向还是无序帧集合 | 打乱帧序后性能下降；否则不主张时序理解 | 2 |
| 7 | `source_geometry_only` | 源位置和尺度是否足以替代下游地形 | 优于常数但显著弱于 full input | 2 |
| 8 | `downstream_bathymetry_shuffle` | 模型是否读取样本匹配的下游地形 | 错配后预测和配对一致性下降 | 2 |
| 9 | `eta_only_vs_eta_speed` | 速度场是否有增量信息 | 若没有稳定增益，则从正式输入删除速度通道 | 3 |

## 3. Hyperparameter Sensitivity

| # | Parameter | Values to Test | What It Tests | Priority |
|---|---|---|---|---:|
| 10 | `prefix_cutoff` | 仅选择波前尚未到达干预区的少量预注册时刻 | 核心结论是否依赖单一截止时刻 | 3 |
| 11 | `spatial_downsample` | 两个预先固定的低分辨率 | 结论是否只是高维特征数量的结果 | 4 |

不执行大规模超参数搜索。所有选择只使用训练地形族；validation/test 不参与截止时刻、阈值或正则化选择。

## 4. Design Choice Comparisons

| # | Name | What It Tests | Priority |
|---|---|---|---:|
| 12 | `array_vs_rendered_image` | PNG 渲染是否损失重要空间信息，并为后续 MLLM 输入形式提供依据 | 4 |
| 13 | `text_ablation_after_unique_information` | 含独有证据/适用域信息的文本是否有增量价值 | 4，当前不运行 |

## 5. Coverage Assessment

该计划回答审稿人最可能提出的五个问题：

- 任务是否真的要求读取 bathymetry；
- 模型是否利用完整时间演化而非末帧；
- 多个输入是否互补，而不是同一答案的冗余渲染；
- 高分是否来自源强、场景 ID、模板或全局幅值捷径；
- 任务结论是否跨独立地形族稳定。

## 6. Unnecessary Ablations

当前暂停：

- R035 移动质量体—SWE2D；
- 更多 P1/P3/P4 公式；
- 大规模地形扩充；
- 模型 zoo 和大规模超参数搜索；
- 真实场址、湿干岸线和三维 CFD；
- 前端或渲染美化；
- 在 spatial v0.2 上继续运行更强模型。

这些工作不能回答 R034 暴露的测量有效性问题。

## 7. Run Order

1. 生成 4—8 个 matched pairs，只做干预区、首次接触时间、早期相似性和未来差异检查；
2. 常数、全局摘要、源区几何和 pair-majority 低成本基线；
3. `full_vs_no_bathymetry`；
4. `full_vs_last_frame_only`；
5. `full_vs_no_dynamics`；
6. 仅前三项通过后运行 time-shuffle、bathymetry-shuffle 和 eta/speed 消融；
7. 冻结 task/data contract，扩到至少两个独立 held-out 地形族；
8. 最后才运行图像模型和多模态大模型。

## 8. Go/No-Go Thresholds

### 配对数据门槛

- 上游地形、源区、初始扰动和非干预参数完全一致；
- 地形差异只在预定义下游区；
- prefix 截止时波前尚未进入干预区；
- 至少 70% 合法 pairs 在一个连续目标上产生有意义差异；
- 到达时间差至少为两个输出间隔，或峰值相对差异至少为 20%；
- 目标差异大于小规模网格/时间步敏感性误差的 5 倍；
- 记录 `pair_id`、干预掩膜、首次接触时间和输入哈希。

### 扩大数据或运行 MLLM 的门槛

- `no_bathymetry` 相比 full 的主要误差至少相对恶化 10%，且 paired bootstrap 95% 置信区间排除零；
- `last_frame_only` 满足同样门槛；
- full 同时优于 `no_dynamics`、`global_summary` 和 `source_geometry_only`；
- matched-pair 判别或排序显著高于随机，无 bathymetry 基线接近随机；
- 上述方向至少在两个独立 held-out 地形族成立；
- leakage、hash、prefix、CFL、质量守恒和目标隐藏检查全部通过。

连续指标优先报告 paired normalized error 和场景族 bootstrap。分类任务可将 Macro-F1 绝对下降 0.10 作为实质差异参考。

### 失败动作

- no-bathymetry 不恶化：修改 matched pairs 或提前 cutoff，不扩大数据；
- last-frame-only 不恶化：重新定义目标或提前 cutoff；
- full 不优于最佳单输入：可保留单一因果任务，但删除多模态互补主张；
- 只有一个 held-out 地形族成立：增加独立地形族，不运行排行榜；
- 只有透明基线全部通过后，才冻结正式数据协议。

## 9. Estimated Compute

- smoke：4—8 pairs，即 8—16 次 CPU 求解；
- pilot：16—32 pairs，即 32—64 次 CPU 求解；
- 透明基线和消融计算成本相对可忽略；
- 在单次运行时间实测前不承诺总 CPU 小时；
- G1/G2 通过前，GPU 和 MLLM 预算为 0。

## 10. 外部审稿视角结论

先证明任务确实要求 bathymetry 和时间历史，再证明多模态模型能否利用它们。不能先运行大模型，再用模型结果反向解释任务有效性。
