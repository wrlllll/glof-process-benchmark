# S3：低成本物理适配器

## 本轮完成范围

当前已把 P1—P4 从软件结构测试函数替换为有文献依据、带适用域声明的低成本适配器：P1 估计冲击区近场最大波，P2 计算跨湖径向衰减并闭合坝前时序，P3 计算漫顶，P4 以超临界剪应力关系筛选累积侵蚀。P0 作为外部场景边界接收入湖参数，因此 P0—P4 已形成首个可执行的弱耦合闭环。该成果仍是 **reduced-order mixed-evidence screening chain**，不是场址高保真物理真值。

实现文件：

- `src/glof_pipeline/physics_modules.py`
- `scripts/run_s3_p1_p2_p3_demo.py`
- `scripts/run_s3_p1_p2_p3_p4_demo.py`
- `scripts/run_s3_p1_p3_demo.py`
- `scripts/run_s3_p3_demo.py`
- `tests/test_s3_p1_impulse.py`
- `tests/test_s3_p2_propagation.py`
- `tests/test_s3_p4_erosion.py`
- `tests/test_s3_counterfactual.py`
- `tests/test_s3_p3_overtopping.py`
- `artifacts/s3/P1_impulse_adapter_v0.1.md`
- `artifacts/s3/P2_radial_propagation_adapter_v0.1.md`
- `artifacts/s3/P4_excess_shear_erosion_adapter_v0.1.md`
- `artifacts/s3/model_registry_delta_v0.1.yaml`
- `artifacts/s3/p3_sensitivity_plan.md`
- `artifacts/s3/p3_sensitivity_results_v0.1.csv`
- `artifacts/s3/p3_sensitivity_summary_v0.1.json`
- `artifacts/s3/R013_lake_level_lowering_counterfactual_v0.1.md`
- `artifacts/s3/counterfactual_lake_lowering_summary_v0.1.json`

## P1 方法冻结

P1 采用 Heller–Hager 的冲量积参数：

\[
P=F S^{1/2}M^{1/4}\left[\cos\left(\frac{6}{7}\alpha\right)\right]^{1/2}
\]

并由 `P` 与冲击点静水深估计近场最大波高、振幅、位置和周期。模块对 Froude 数、相对厚度、相对质量、相对密度、相对体积、相对宽度、`P` 和入水角共八项条件逐项检查；任一条件越界时，P1 输出状态为 `out_of_domain`，下游阶段停止运行。

该结果是冲击区近场最大波，不是到达冰碛坝前的波高。公式、变量、有效域、反证和验证详见 `artifacts/s3/P1_impulse_adapter_v0.1.md` 与 `literature/P1_method_three_way_scan_v0.1.md`。

## P2 方法冻结

P2 采用 VAW 211 的三维自由径向传播关系：

\[
H_d=\frac{3}{2}P^{4/5}\cos^2\left(\frac{2\gamma}{3}\right)(r/h)^{-2/3}h
\]

并由 `a_d=4H_d/5`、经验周期关系和有限振幅波速计算坝前标量波参数及到达时间。由于 P3 需要过程线，当前以一阶 solitary-wave `sech²` 形式构造 `η(t)`，再由深度平均平移速度关系构造 `u(t)`。

模块检查 `r/h`、传播方向、是否离开近场、破波阈值和波型判据五项条件；任一越界时 P2 标记为 `out_of_domain` 并停止 P3—P4。该方法不解析真实湖底、反射、折射、浅化、岸线爬高或多波干涉；标量传播公式与时序闭合也必须分别解释。详见 `artifacts/s3/P2_radial_propagation_adapter_v0.1.md` 与 `literature/P2_method_three_way_scan_v0.1.md`。

## P3 方法冻结

采用标准自由出流堰流关系：

\[
Q(t)=C\,L\,H(t)^{3/2}
\]

其中：

- `Q(t)`：漫顶流量，m³/s；
- `C`：SI 制堰流系数，单位 m^0.5/s；
- `L`：有效溢流宽度，沿坝轴方向计量；
- `H(t)`：上游能量线高程相对坝顶的超高，m；
- `H(t)=max[0, z(t)+u(t)^2/(2g)-z_crest]`。

USACE HEC-RAS 技术参考给出同一形式，并说明自由出流宽顶堰的 SI 系数常见范围为 1.38–1.71；文档同时要求以能量线而非单纯水面线计算水头。[USACE HEC-RAS, High Flow Computations](https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/6.5/modeling-bridges/hydraulic-computations-through-the-bridge/high-flow-computations)

本实现采用 `C=1.45 m^0.5/s` 作为未标定的矩形宽顶堰起始值，并在结果中保留系数、参考范围与是否越界。该默认值只是起始参数，不构成对具体冰碛坝的标定。

## P4 方法冻结

P4 采用超临界剪应力侵蚀关系 `E=Kd·max(τ−τc,0)`，以 P3 的时变坝顶水深计算水流剪应力，并由坝料粒径、密度、内摩擦角、孔隙比和不均匀系数估计 `τc` 与 `Kd`。模块同时计算固定坝顶下界和单向坝顶降低反馈上界，输出累积侵蚀深度结构区间。

当累积侵蚀深度达到初始超高时，只标记失稳筛选阈值跨越。由于切沟横向扩展、溯源侵蚀、坝坡坍塌、湖面下降和溃口水力没有求解，发生有效侵蚀时 `breach_formed` 保持 `null`，也不输出未经统计校准的数字概率。公式、单位、证据与反证详见 `artifacts/s3/P4_excess_shear_erosion_adapter_v0.1.md` 和 `literature/P4_method_three_way_scan_v0.1.md`。

## 关键语义修正

`L` 不能直接等同于原场景中的 `crest_width_m`。后者通常容易被理解为坝顶顺水流方向的顶宽，而堰流公式中的 `L` 是沿坝轴方向实际发生溢流的有效宽度。因此新模块要求调用方显式传入 `effective_weir_length_m`，避免单位正确但物理方向错误。

## 为什么它只能是低成本适配器

三维冰湖涌浪研究把过程分为入湖、涌浪生成、跨湖传播、坝面爬高、漫顶和反射等阶段，并指出复杂湖底条件下的传播与爬高很难由简单经验式准确描述；强涌浪还可能具有不可忽略的垂向加速度。[McKinney et al., 2018](https://doi.org/10.5194/nhess-18-1373-2018)

实验与理论研究还表明，单次涌浪不一定造成溃坝，反复漫顶与侵蚀累积可能决定最终是否形成溃口。[Balmforth et al., 2008](https://doi.org/10.1029/2007JF000756) 另有刚性理想坝实验提出首波漫顶体积关系，但研究对象与天然可侵蚀冰碛坝之间仍存在明显尺度和材料差异。[Lu et al., 2022](https://doi.org/10.1016/j.enggeo.2022.106763)

因此本模块只回答：**给定坝前水位—速度过程线，在自由出流和固定坝形假设下，如何生成一个可追溯的 Q(t)、漫顶体积、历时与状态。** 它不替代三维涌浪求解，也不模拟侵蚀反馈或溃口增长。

## 适用条件与显式限制

适用条件：

1. 可把坝顶局部出流近似为宽顶堰；
2. 下游尾水不控制出流，即自由、非淹没出流；
3. 已知有效溢流宽度；
4. P2 能提供严格递增时间轴上的坝前水位与速度过程线；
5. 用途是筛选、情景生成或模块对照，而不是工程设计定值。

当前不覆盖：

- 强三维爬高与明显垂向加速度；
- 尾水淹没修正；
- 坝顶形态随侵蚀实时变化；
- 多次反射波导致的累积侵蚀；
- 参数标定和输出置信区间。

## 自动验证

`python -m unittest discover -s tests -v` 当前共 37 项测试全部通过，其中 P1 新增 6 项、P2 新增 7 项、P3 及其敏感性分析新增 10 项、P4 新增 7 项、R013 新增 3 项。P1 重点验证：

1. 公式结果与手算一致；
2. 八项有效域均被显式检查；
3. 越域后 P2—P4 不再执行；
4. 缺失必要几何或物性输入时明确失败，不静默补默认值；
5. 其他条件不变时，增大入湖体积不会降低近场波高；
6. P1 和 P3 同时替换后仍可通过原有接口运行。

P2 基础验证包括：

1. 参考场景逐项复现径向传播公式；
2. 五项有效域检查完整保存；
3. 距离和方向变化产生正确衰减方向；
4. 越域时阻断 P3—P4；
5. 缺失传播几何时显式失败；
6. 水位、速度和到达时间满足时序闭合；
7. 替换 P2 后 P3 输出发生实质变化。

P3 基础验证包括：

1. 1 m 恒定能量水头与解析堰流公式一致；
2. 脉冲过零点采用线性插值，历时定义明确；
3. 无漫顶状态显式输出零流量与零体积；
4. 非单调时间轴被拒绝；
5. 替换 P3 后 P0—P4 接口保持不变；
6. 增加坝顶高程/干舷不会增加漫顶体积。

P4 基础验证包括：

1. 材料关系、临界剪应力和侵蚀率与公式一致；
2. 无漫顶时显式返回零侵蚀；
3. 缺失材料输入时失败，不静默补值；
4. 埋冰坝体标记为域外；
5. 延长同强度加载不会降低侵蚀量；
6. 阈值跨越也不伪造完整溃口或数字概率；
7. P1—P4 可连续运行并保留逐阶段 provenance。

R013 反事实验证包括：

1. 生成器只改变干预描述、湖面高程及其派生超高；
2. 非正或非有限降低量被拒绝；
3. 双场景运行通过 13/13 项最小性和方向性检查，且导出的执行场景通过 Scenario Schema。

演示命令：

```powershell
python scripts/run_s3_p1_p3_demo.py
python scripts/run_s3_p1_p2_p3_demo.py
python scripts/run_s3_p1_p2_p3_p4_demo.py
python scripts/run_s3_p3_demo.py
python scripts/run_s3_lake_level_lowering_counterfactual.py
```

当前 P1—P2—P3 合成演示中，冲量积参数为 1.049355，P1 近场最大波高为 28.869255 m；在假定 `r=1000 m`、`γ=0°` 时，P2 坝前波高为 10.579034 m、最大增水为 8.463227 m、到达时间为 39.365958 s；P3 峰值流量为 40.46069 m³/s、漫顶体积为 95.756269 m³。传播几何和其他场址输入仍是合成假设，因此不能解释为 Palcacocha 的真实预测。

旧的 P1+P3 演示保留为接口回归基线，其中 toy P2 会得到 P3 峰值 935.44793 m³/s、体积 12732.01679 m³。它与当前结果的巨大差异正说明 P2 方法选择会直接改变下游标签，而不是证明任一数值已经完成场址校准。

当前 P1—P4 演示继续把上述 P3 过程线传入 P4，得到临界剪应力 22.191108 Pa、最大剪应力区间 352.695207–352.743276 Pa 和累积侵蚀深度区间 0.000186330–0.000186364 m。侵蚀状态为 `local_erosion`，8 m 失稳阈值未达到，`breach_formed` 与 `erosion_probability` 均为 `null`。坝料参数来自实验类比假设，因此该结果不是 Palcacocha 安全性结论。

## P3 参数包络

运行命令：

```powershell
python scripts/run_s3_p3_sensitivity.py
```

使用 `C={1.38,1.45,1.71}`、`L={12.5,25,50} m` 的九点网格和一个去掉速度水头的组件消融。7 项方向性与解析一致性检查全部通过。网格内峰值和体积最大/最小比约为 4.95652；`C` 与 `L` 只缩放流量和体积，不改变状态与历时。加入速度水头相对纯水位计算使基线峰值增加 2.746%、体积增加 3.327%、历时增加 0.794%。详细解释见 `artifacts/s3/findings.md`。

这里的三个 `L` 是设计扰动而非现场测量；该历史参数包络仍使用 toy P2，只用于隔离 P3 行为，不能作为 Palcacocha 场址预测。

## 文献检索记录

- 检索日期：2026-11-27；
- 主要入口：USACE/USBR 官方技术文档、NHESS、JGR、Engineering Geology；
- 关键词：`broad crested weir equation`、`energy head`、`glacial lake impulse wave overtopping`、`moraine dam wave-induced erosion`；
- 纳入标准：能直接支持公式、变量语义、过程阶段或适用域判断的官方文档和原始研究；
- 排除：仅作二手概述且不能核对方法定义的网页。

P4 另于 2026-11-30 检索 Environmental Earth Sciences、NHESS、JGR Earth Surface 和 JFM，筛选过程、候选方法与反证记录在 `literature/P4_method_three_way_scan_v0.1.md`。

## R013 湖面降低反事实

已完成湖面降低 5 m 的受控反事实。湖面由 4562 m 降至 4557 m，超高由 8 m 增至 13 m；P3 由脉冲漫顶转为不漫顶，P4 由局部侵蚀转为无侵蚀，13/13 项自动检查通过。这里固定了湖容、冲击点水深、湖盆几何、入湖体和模型版本，目的是隔离超高效应并验证流程方向性；它不是包含真实湖盆高程—面积—体积关系的场址预测。

## 下一步

S3-P1—P4 v0.1 和 R013 已完成，低成本弱耦合闭环及首个反事实对已经建立。下一顺序为：

1. 建立基础场景和湖面降低场景的 P0—P4 同步时序可视化；
2. 联动三维场景、二维过程线和过程状态图，并保存帧级 provenance；
3. 对关键输入与结构闭合做参数包络和高保真反证；
4. 可视化闭环后进入批量场景生成和 Benchmark 任务冻结。

## AI 使用声明

本阶段使用 AI 辅助检索、代码实现和文字整理；公式与方法边界由上述官方技术文档和原始论文核对。后续用于论文时仍需由研究者复核变量语义、原始文献全文及具体案例参数。

