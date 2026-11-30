# P4 漫顶侵蚀响应方法三段式扫描 v0.1

## 研究问题与筛选标准

目标是把 P3 的漫顶过程线转换为可追溯的坝料侵蚀响应，同时避免把“发生漫顶”直接标为“形成溃口”。首版方法必须消费时变漫顶输入、显式包含材料抗蚀性、能表达累积效应，并允许在缺少完整溃口动力学时输出区间或未判定状态。

检索日期为 2026-11-30。检索入口包括 Environmental Earth Sciences、NHESS、JGR Earth Surface、Journal of Fluid Mechanics 和 Engineering Geology；关键词包括 `moraine dam surge overtopping erosion criterion`、`wave induced erosional incision`、`landslide dam erodibility excess shear` 和 `impulse wave erodible moraine dam`。纳入能够核对侵蚀公式、参数单位、失稳判据或关键反证的原始研究；排除只给最终经验溃口宽度、但不描述侵蚀启动与累积过程的方法。

## 1. Zhou et al. (2026)：涌浪作用下冰碛坝漫顶失稳判据

来源：Zhou, Y., Wang, B., He, Q., Wang, F., Shi, C., et al. (2026). *Investigation on the overtopping failure of moraine dams under avalanche-induced surge waves*. Environmental Earth Sciences, 85, 222. [DOI](https://doi.org/10.1007/s12665-026-12951-z)

- **WHY**：单一最大波高不能描述多次反射波对坝顶和坝坡的累积侵蚀，也不能解释为什么部分漫顶事件没有形成溃口。
- **HOW**：通过冰碛坝水槽试验，把侵蚀分为颗粒起动、切口/冲沟形成、加速侵蚀和衰减四个阶段；采用超临界剪应力侵蚀率 `dh/dt=Kd(τ−τc)`，逐次累积有效侵蚀历时。
- **WHAT**：只有同时满足正漫顶高度和剪应力超过材料临界值的波次才产生有效侵蚀；当累计侵蚀深度使有效坝高低于上游水位时，判为失稳。研究强调首波通常不足以形成明显切口，后续反射波的累计作用非常关键。

证据等级：**A（首版 P4 过程与阈值来源）**。研究对象直接对应无埋冰冰碛坝涌浪侵蚀，并给出完整公式和试验反例；但试验槽宽 0.4 m、几何比例约 1:250，不能把其结果直接当作 Palcacocha 场址标定。

## 2. Chang & Zhang (2010)：材料抗蚀参数与全过程溃口模型

来源：Chang, D. S., & Zhang, L. M. (2010). *Simulation of the erosion process of landslide dams due to overtopping considering variations in soil erodibility along depth*. Natural Hazards and Earth System Sciences, 10, 933–946. [论文与 PDF](https://doi.org/10.5194/nhess-10-933-2010)

- **WHY**：坝体侵蚀速度不仅由水流强度决定，还受孔隙比、级配、细料含量、粒径和材料随深度变化控制。
- **HOW**：把 Saint-Venant/宽顶堰水力、超临界剪应力侵蚀、坝坡稳定和溃口几何演化耦合；使用汶川地震后两座滑坡坝 27 个现场点的抗蚀试验建立 `Kd=20075e^4.77Cu^-0.76`，并给出 `Kd`、`τc` 和侵蚀率的单位。
- **WHAT**：均一材料参数难以正确预测溃口时间和洪峰；现场测得的深度分层抗蚀性优于单一经验值。对于细料不足的粗颗粒材料，可采用基于 `d50`、密度和内摩擦角的临界剪应力关系。

证据等级：**A（参数语义和单位来源）**。包含现场抗蚀试验、案例复现和公式单位，但对象主要是地震滑坡坝；向冰碛坝迁移时必须保留结构不确定性。

## 3. Balmforth et al. (2008)：单波溃坝假设的反证

来源：Balmforth, N. J., von Hardenberg, J., Provenzale, A., & Zammett, R. (2008). *Dam breaking by wave-induced erosional incision*. Journal of Geophysical Research: Earth Surface, 113, F01020. [DOI](https://doi.org/10.1029/2007JF000756)

- **WHY**：需要判断一次位移波能否在短暂过坝时间内侵蚀到触发灾变切口。
- **HOW**：用砂砾可侵蚀坝体水槽试验，并将浅水方程与经验侵蚀律耦合。
- **WHAT**：单个首波通常不足以切出溃口；首波激发的长时驻波反复漫顶，累积侵蚀后才可能进入灾变切割。研究同时指出，漫顶也可能排出足够水量，使湖面降低并终止进一步侵蚀。

证据等级：**A（机制反证）**。实验和理论共同支持“漫顶不等于溃坝”，但材料与几何仍是理想化条件。

## 三源综合与实现选择

共同 **WHY** 是区分水动力加载、有效侵蚀和完整溃口三个不同状态。三项研究都不支持由一次峰值流量直接映射确定性溃坝标签。

首版 P4 采用以下组合：

1. 以 Zhou et al. (2026) 的超临界剪应力侵蚀率和累计深度阈值为过程主线；
2. 以 Chang & Zhang (2010) 明确 `Kd`、`τc` 的材料关系与单位；
3. 以 Balmforth et al. (2008) 约束标签语义：当前 P2 未模拟反射波，不能输出确定性溃口；
4. 计算“固定坝顶”下界与“单向坝顶降低反馈”上界，形成结构区间；
5. 只输出侵蚀等级、累积侵蚀深度区间和失稳阈值状态，不生成未经标定的概率。

## 硬边界

- 仅适用于非黏性、无埋冰的坝料筛选；黏性或冰核坝直接标记为域外。
- `Kd` 和 `τc` 的现场试验值优先于经验关系；当前材料参数只是实验类比假设。
- 阈值跨越表示后续持续出流可能建立，不等于已模拟完整溃口、溃口宽度或溃口洪峰。
- 当前 P2 是单个 solitary-wave 闭合，未包含反射波、多波干涉和湖面下降，因此 P4 结果是条件性下游响应。
- 首版不计算侵蚀概率；没有统计校准样本时，数字概率会制造虚假精度。

## AI 使用声明

本扫描使用 AI 辅助检索、公式定位、候选比较和文字整理。进入实现的公式、单位与关键反证均由同行评审原始研究核对；用于论文或真实场址前仍需人工复核材料试验数据、尺度效应和公式转写。
