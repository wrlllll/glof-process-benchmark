# S3-P1：Heller–Hager 初始涌浪适配器 v0.1

## 功能边界

本模块把入湖质量体的体积、速度、角度、密度、宽度、厚度和冲击点静水深转换为**冲击区近场最大波**的振幅、波高、周期与发生位置。它不负责跨湖传播、三维扩散、坝前爬高或漫顶。

方法来源为 Heller 与 Hager 的 impulse product parameter 原始研究及 ETH VAW 计算手册：[Heller & Hager, 2010](https://doi.org/10.1061/(ASCE)WW.1943-5460.0000037)、[VAW Mitteilung 211](https://ethz.ch/content/dam/ethz/special-interest/baug/vaw/vaw-dam/documents/das-institut/mitteilungen/2000-2009/211.pdf)。方法比较与反证见 `literature/P1_method_three_way_scan_v0.1.md`。

## 公式

\[
F=\frac{V_s}{\sqrt{gh}},\quad
S=\frac{s}{h},\quad
M=\frac{\rho_s V}{\rho_w b h^2}
\]

\[
P=F S^{1/2}M^{1/4}\{\cos[(6/7)\alpha]\}^{1/2}
\]

\[
H_M=(5/9)P^{4/5}h,\quad
a_M=(4/9)P^{4/5}h
\]

\[
x_M=(11/2)P^{1/2}h,\quad
T_M=9P^{1/2}(h/g)^{1/2}
\]

其中 `V_s` 在第一式中表示入水速度，而第三式中的 `V` 表示有效入湖体积；代码使用不同变量名，避免原文符号复用造成混淆。

## 输入扩展

场景 Schema 新增四个可选字段，物理 P1 运行时必须提供：

- `trigger.entry_width_m`；
- `trigger.entry_thickness_m`；
- `environment.lake.impact_water_depth_m`；
- `environment.lake.water_density_kg_m3`。

这些字段不从总体积自动反推。特别是冲击点静水深不能用全湖平均水深冒充，除非来源明确标为假设。

## 域检查

模块逐项保存并检查：

- `0.86 ≤ F ≤ 6.83`；
- `0.09 ≤ S ≤ 1.64`；
- `0.11 ≤ M ≤ 10.02`；
- `0.59 ≤ ρ_s/ρ_w ≤ 1.72`；
- `0.05 ≤ V/(b h²) ≤ 5.94`；
- `0.74 ≤ b/h ≤ 3.33`；
- `0.17 ≤ P ≤ 8.13`；
- `30° < α < 90°`。

任一主要条件越界时，P1 状态为 `out_of_domain`，P2—P4 自动标记为 `not_applicable`，避免越域结果继续生成伪物理标签。

## 合成演示

当前演示输入为 `V=800000 m³`、`V_s=35 m/s`、`s=15 m`、`b=100 m`、`h=50 m`、`ρ_s=900 kg/m³`、`ρ_w=1000 kg/m³`、`α=35°`。这些值用于软件与公式验证，不是统一的 Palcacocha 实测参数。

输出为：

- `P = 1.049355405`；
- 最大波振幅 `23.095404 m`；
- 最大波高 `28.869255 m`；
- 最大波周期 `20.813941 s`；
- 最大波位置距冲击点 `281.704637 m`。

Palcacocha 公开技术材料中，100 万 m³、15 m 厚、32 m/s 的中等雪崩情景得到约 21 m 最大波高，因此当前合成输出处于既有情景的同一量级，但输入并不完全相同，不能称为复现或校准。[Chisolm & McKinney 技术材料](https://sinia.minam.gob.pe/sites/default/files/siar-ancash/archivos/public/docs/chisolm_usinghydrodynamicmodelpredictimpactavalancheeventslakepalcacochaperu.pdf)

## 不确定性与反证

VAW 汇总给出的拟合优度显示，波幅和波高关系明显强于位置和周期关系；代码将 `R²={0.88, 0.82, 0.23, 0.33}` 写入不确定性记录。雪崩材料实验还报告与 Heller–Hager 数据集存在约 2–4 倍系统差异，说明天然雪冰岩混合体的材料效应不能由域内检查消除。[Zitti et al., 2016](https://doi.org/10.1002/2016JF003891)

因此 P1 输出只适用于低成本情景筛选和 P2 输入，不是场址危险性真值。

## 验证

新增 6 项自动测试：

1. 合成参考输入逐项复现手册公式；
2. 八个域检查全部被记录；
3. 入湖体积增大时近场波高增大；
4. 宽度、厚度、冲击点水深或水密度缺失时均显式失败；
5. 入水角越域时阻断 P2—P4；
6. P1 和 P3 同时替换后接口保持不变。

运行命令：

```powershell
python scripts/run_s3_p1_p3_demo.py
python -m unittest discover -s tests -v
```

## AI 使用声明

本实现使用 AI 辅助检索、公式转写、代码与测试生成。公式、变量定义和有效域已与原始论文页面及 ETH VAW 手册交叉核对；用于论文和真实场址前仍需人工复核原文及输入数据来源。

