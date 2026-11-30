# S3-P2：三维径向传播适配器 v0.1

## 功能边界

本模块把 P1 的冲量积参数和近场波特征传播到坝前，输出坝前波高、最大增水、周期、波速、到达时间以及水位—速度过程线。方法采用 [VAW Mitteilung 211](https://ethz.ch/content/dam/ethz/special-interest/baug/vaw/vaw-dam/documents/das-institut/mitteilungen/2000-2009/211.pdf) 的三维自由径向传播关系。

它是恒定代表水深和直线路径下的降阶传播模型，不解析湖盆网格、反射、折射、浅化和岸线爬高。

## 公式

\[
H_d=\frac{3}{2}P^{4/5}\cos^2\left(\frac{2\gamma}{3}\right)(r/h)^{-2/3}h
\]

\[
a_d=\frac{4}{5}H_d,\qquad
T_d=15(H_d/h)^{1/4}(h/g)^{1/2}
\]

\[
c_d=[g(h+a_d)]^{1/2},\qquad L_d=T_dc_d
\]

到达时间以路径平均振幅计算平均波速：

\[
\bar c=[g(h+(a_M+a_d)/2)]^{1/2},\qquad t_a=r/\bar c
\]

手册允许在两点之间使用平均振幅和平均水深计算波速；当前水深仍采用冲击区代表水深，因此该结果不包含真实湖底起伏。

## 过程线闭合

标量波参数不能直接生成 P3 所需时序。首版采用 [VAW Mitteilung 204](https://ethz.ch/content/dam/ethz/special-interest/baug/vaw/vaw-dam/documents/das-institut/mitteilungen/2000-2009/204.pdf) 给出的一阶 solitary-wave 形式：

\[
\eta(t)=a_d\operatorname{sech}^2[kc_d(t-t_a)],\qquad
k=\sqrt{\frac{3a_d}{4h^3}}
\]

并用深度平均平移速度闭合：

\[
u(t)=\frac{c_d\eta(t)}{h+\eta(t)}
\]

该过程线是可替换的物理参数化闭合，不是二维或三维水动力求解结果。

## 新增场景输入

- `environment.dam.impact_to_dam_distance_m`；
- `environment.dam.wave_propagation_angle_deg`。

当前合成场景使用 `r=1000 m`、`γ=0°`，均为演示假设而非统一的 Palcacocha 实测值。

## 域检查

模块逐项保存并检查：

1. `5 ≤ r/h ≤ 30`；
2. `−90° ≤ γ ≤ 90°`；
3. `r/h > x_M/h`，即坝前点位于近场最大波位置之外；
4. `a_d/h ≤ 0.78`，避免把破碎 solitary wave 当作解析脉冲；
5. 二维波型分类结果不发生判据重叠。

任一条件越界时，P2 状态为 `out_of_domain`，P3—P4 自动标记为 `not_applicable`。

## 合成演示结果

以当前 `PALCACOCHA_TOY_001` 合成参数运行：

- P1 近场最大波高：`28.869255 m`；
- 传播距离：`1000 m`，相对距离 `r/h=20`；
- 坝前波高：`10.579034 m`；
- 坝前最大增水：`8.463227 m`；
- 坝前周期：`22.967343 s`；
- 坝前波速：`23.948367 m/s`；
- 到达时间：`39.365958 s`；
- P3 峰值漫顶流量：`40.46069 m³/s`；
- P3 漫顶体积：`95.756269 m³`。

相比仍使用固定衰减和 Gaussian 脉冲的 toy P2，P3 峰值由 `935.44793 m³/s` 降至 `40.46069 m³/s`。这不是场址校准结论，而是说明传播模型选择会实质改变后续漫顶标签。

## 自动验证

新增 7 项测试：

1. 参考场景逐项复现 VAW 211 公式；
2. 五项 P2 有效域检查完整保存；
3. 距离增加或偏离主传播方向时波高降低；
4. `r/h` 越界时阻断 P3—P4；
5. 传播几何缺失时显式失败；
6. 水位峰值、到达时间和速度满足 solitary-wave 闭合；
7. 物理 P2 相对 toy P2 会实质改变 P3 输出。

运行命令：

```powershell
python scripts/run_s3_p1_p2_p3_demo.py
python -m unittest discover -s tests -v
```

## 限制

- 三维衰减关系由二维公式类比转换，VAW 211 明确指出缺少直接验证；
- 真实湖盆中传播受水深、岸线、反射、折射和浅化控制；
- 二维波型分类不能可靠代表三维传播后的波型；
- `sech²` 过程线是闭合假设，不是 CFD 输出；
- 当前输入仍为合成参数，不能解释为 Palcacocha 危险性预测。

## AI 使用声明

本实现使用 AI 辅助检索、公式转写、代码和测试生成。方法公式、有效域和关键限制已与 ETH VAW 原始报告核对；用于论文与真实场址前仍需人工复核输入来源和高保真对照。
