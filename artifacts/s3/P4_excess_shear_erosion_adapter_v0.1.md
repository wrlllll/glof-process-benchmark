# S3-P4：超临界剪应力累积侵蚀筛选器 v0.1

## 功能边界

本模块消费 P3 的坝顶漫顶过程线，结合坝料粒径、饱和密度、内摩擦角、孔隙比和不均匀系数，输出坝顶累积侵蚀深度区间、最大剪应力区间、侵蚀响应等级与失稳阈值状态。

它不是完整溃口模型：不计算切沟横向扩展、溯源侵蚀、坝坡坍塌、湖面下降、最终溃口几何或溃口洪峰。因此，只要发生有效侵蚀，`breach_formed` 保持 `null`；阈值跨越也只表示“需要进入高保真溃口模型”，不表示已经观测或模拟到溃坝。

## 公式与单位

采用 [Zhou et al. (2026)](https://doi.org/10.1007/s12665-026-12951-z) 的超临界剪应力形式：

\[
E=K_d\max(\tau-\tau_c,0)
\]

其中 `E` 的原始单位为 `mm³/(m²·s)`，`K_d` 为 `mm³/(N·s)`，`τ` 和 `τ_c` 为 Pa。代码乘以 `10⁻⁹`，把 `mm³/m²` 转换为侵蚀深度 m。

坝顶浅层涌浪速度、曼宁系数与剪应力为：

\[
v=2.23\sqrt{g\Delta H},\qquad
n=\frac{d_{50}^{1/6}}{12},\qquad
\tau=\frac{\rho_wgn^2v^2}{\Delta H^{1/3}}
\]

材料参数关系依据 [Chang & Zhang (2010)](https://doi.org/10.5194/nhess-10-933-2010)：

\[
K_d=20075e^{4.77}C_u^{-0.76}
\]

\[
\tau_c=\frac{2}{3}gd_{50}(\rho_s-\rho_w)\tan\varphi
\]

当累计侵蚀深度达到初始超高时，失稳筛选阈值被跨越。该阈值只表示有效坝顶可能低于初始湖面，不能替代后续溃口水力—形态反馈。

## 结构区间

首版同时计算两条路径：

- 下界：坝顶高程固定，侵蚀不反过来增大漫顶水深；
- 上界：累计侵蚀单向降低坝顶，使后续有效漫顶水深增加，但不反馈到 P3 流量和湖面。

这一区间表示模型结构包络，不是统计置信区间，也不是概率分布。

## 新增场景输入

- `environment.dam.grain_size_d50_m`；
- `environment.dam.saturated_density_kg_m3`；
- `environment.dam.internal_friction_angle_deg`；
- `environment.dam.void_ratio`；
- `environment.dam.uniformity_coefficient`；
- `environment.dam.material_source_type`；
- `environment.dam.material_source_id`。

当前合成场景采用 `d50=5.57 mm`、`ρs=1870 kg/m³`、`φ=35°`、`e=0.7`、`Cu=27.77`，取自 Zhou et al. (2026) 的水槽材料作为实验类比，并明确标为 `assumed`，不是 Palcacocha 现场观测。

## 适用域

模块逐项检查：

1. `material_class=noncohesive`；
2. `buried_ice_presence=absent`；
3. 坝料饱和密度大于水密度；
4. `Cu≥1`。

任一条件不满足时，P4 状态为 `out_of_domain`，侵蚀深度和失稳状态不计算。无漫顶时，P4 状态为 `not_applicable`，侵蚀深度为零且 `breach_formed=false`。

## 合成演示结果

当前 P1—P4 连续演示得到：

- P3 漫顶峰值流量：`40.46069 m³/s`；
- P3 漫顶体积：`95.756269 m³`；
- P3 漫顶历时：`4.103322 s`；
- 临界剪应力：`22.191108 Pa`；
- 最大坝顶剪应力区间：`352.695207–352.743276 Pa`；
- 累积侵蚀深度区间：`0.000186330–0.000186364 m`；
- 侵蚀状态：`local_erosion`；
- 失稳阈值：`not_reached`；
- `breach_formed=null`；
- `erosion_probability=null`。

该数值只说明在当前“单脉冲 + 实验类比材料”假设下，首波侵蚀量远小于 8 m 初始超高。它不证明真实坝体安全，也不能覆盖反射波反复漫顶。

## 自动验证

新增 7 项测试：

1. `Kd`、`τc` 和侵蚀率逐项复现公式；
2. 无漫顶时不要求材料输入且不生成溃口；
3. 缺失必要材料参数时显式失败；
4. 埋冰坝体标记为域外；
5. 延长同强度加载不会降低侵蚀深度；
6. 即使筛选阈值跨越，也不伪造 `breach_formed=true` 或数字概率；
7. P1—P2—P3—P4 可通过原接口连续运行。

运行命令：

```powershell
python scripts/run_s3_p1_p2_p3_p4_demo.py
python -m unittest discover -s tests -v
```

## 未覆盖过程

- 反射波与多波干涉；
- 黏性和冰核坝破坏；
- 切沟横向扩展、溯源侵蚀及坝坡坍塌；
- 材料随深度的非均质性和粗化；
- 湖面下降、持续出流和溃口流量反馈；
- 最终溃口宽度、深度和洪峰过程线。

## AI 使用声明

本实现使用 AI 辅助检索、公式转写、代码和测试生成。公式单位、材料参数和关键反证已与原始同行评审研究核对；用于论文与场址分析前仍需以现场坝料试验和高保真溃口模型复核。
