# 面向灾害演进的多模态条件推理与预测可靠性评测——以冰湖涌浪漫顶为例

**GLOF Process Benchmark** · 2026 年 12 月 22 日 · R014 第十二轮

**涌浪还在湖中传播，模型能提前判断水会不会越过坝顶吗？** 给定湖盆与坝体剖面、初始条件和一段观测，我们关注模型用到了哪些信息、何时能给出可靠预测，以及来波估计的误差何时会改变漫顶判断。

> **当前阶段**　R014 正在检验参考答案和任务设计。已完成峰高、脉宽、删峰与前导峰时刻试验，第九轮跨算法复算并核对水槽偏差，第十一轮比较时间加密与沿程观测，本轮接入 GPT 和三种时序模型。所有结果仅用于开发，未形成正式排名，也不能用于真实冰湖预警。

[研究问题](#研究问题) · [实验发现](#实验发现) · [历史观测的作用](#历史观测的作用) · [第十二轮复现](artifacts/benchmark/r014/models/README.md) · [第十一轮复现](artifacts/benchmark/r014/stations/README.md) · [第十轮复现](artifacts/benchmark/r014/update/README.md) · [第九轮复现](artifacts/benchmark/r014/crosscheck/README.md) · [第八轮复现](artifacts/benchmark/r014/lead/README.md) · [第七轮复现](artifacts/benchmark/r014/shape/README.md) · [第六轮复现](artifacts/benchmark/r014/six/README.md) · [第五轮复现](artifacts/benchmark/r014/margin/README.md) · [第四轮复现](artifacts/benchmark/r014/history/README.md) · [仓库导航](#仓库导航) · [快速开始](#快速开始)

## 第十二轮发现

**三种时序分类器完成训练与分组留出测试。** 720 条工况只包含六种不同的入口波形。几何和波族都留出时，按 2.5 mm 标签复核，LSTM、Transformer、PatchTST 分类改编分别答对 585、563、566 题。同输入的逻辑回归答对 632 题。新增模型在本批数据上没有超过简单基线。

GPT 另外完成 28 题文字和 28 题图表的候选筛选。每种输入共用一次上下文，各答对 28/28。题目给出了参考模拟结局，不能据此评价无候选表的水动力预测。独立图表抽查和分组结果分别记录。

[模型接入与复现](artifacts/benchmark/r014/models/README.md) · [时序模型结果](artifacts/benchmark/r014/models/sequence_scores.csv) · [GPT 分组结果](artifacts/benchmark/r014/models/gpt_scores.csv) · [逐题抽查](artifacts/benchmark/r014/models/gpt_spot.csv)

## 第十一轮发现

**同样拿到 30 个水位读数，加密入口采样和增加沿程测站的效果有多大？** 在固定峰高和脉宽的 54 个合格工况中，310 对异结局里，单看入口整秒记录仍有 148 对可能混淆。加上四站整秒水位，剩 27 对。改用入口每 0.20 秒一次的记录，按 ±5 mm 读数误差，这一批全部可分。

换用第七轮变峰高、变脉宽的候选库，即使每毫秒读取入口也有 12 对可能混淆。定向复核后 11 对保持足够的过阈裕度，其中 9 对加入四站整秒水位和流量仍有相容记录。另对第十轮文字题复测 Qwen2.5-1.5B，两个小模型在主提示下均未正确识别 12 道信息不足题。

[设计与反例](artifacts/benchmark/r014/stations/README.md) · [同一读数预算](artifacts/benchmark/r014/stations/phase.csv) · [相容记录](artifacts/benchmark/r014/stations/midpoint.csv) · [文字题对照](artifacts/benchmark/r014/stations/models.csv)

## 第十轮发现

**要判断结局，至少需要补读几个时刻？** 已知每整秒的入口水位，四个候选工况下，3∶1 坡面补读 3.15 秒即可，6∶1 坡面还要看前面的波。扩大到第八轮 55 个合格工况后，保证区分所有相反结局所需的补读次数分别升至 **2 和 4 次**。这个数字取决于候选范围，不能直接用于实地布设。

给定带结局的模拟参考表，SmolVLM 在文字与图表主提示下均把 28 题全部判为过阈。仅凭末次补读查表就能答对 25 题。为检验两次观测是否都被利用，另设一组三题，分别固定其中一个读数仍能找到相反结局。该模型未能同时答对三题。这里只检验给定候选表后的信息筛选。

[试验设计与最少次数证明](artifacts/benchmark/r014/update/README.md) · [候选库扩展](artifacts/benchmark/r014/update/expanded.csv) · [提示敏感性](artifacts/benchmark/r014/update/scores.csv) · [两次读数对照](artifacts/benchmark/r014/update/joint.csv)

## 第九轮发现

**固定的 8 个工况在三种数值格式、四组网格与步长设置下都保留原判断。** 入口第一峰从 3.3 秒提前到 3.2 秒，后两峰固定在 3.7 和 4.1 秒，两种坡面均从过阈变为未过阈。前两峰相隔 1.9 秒时，仅 3∶1 坡面过阈。工况选自已知结果，8 题中 5 题过阈。此前筛掉的 9 题继续不计分。

6∶1、间隔 0.4 秒时，即便在 1.25 mm 网格，两种方法的首次过阈时间仍相差约 0.12 秒。另在 UKCRF 单波水槽，三种无摩阻浅水计算都低估了约五分之一的 40 秒累计过水量。当前结果支持把这些工况用于开发过阈判断题，尚无依据按 0.1 秒精度给到达时间打分，也缺少三峰实测验证。

**同一对题也可能因为采样而无法区分。** 从 0 秒起每 0.25 秒记录一次入口水位，在 3.00、3.25、3.50 秒两题均读到约 0、68.28、0 mm，其余记录也完全相同。若只提供这些水位值和相同几何，要求模型分出不同答案就缺少信息。[采样起点与读数误差试验](artifacts/benchmark/r014/crosscheck/sampling.csv)

[比较方案、实验出处及限制](artifacts/benchmark/r014/crosscheck/README.md) · [逐题结果](artifacts/benchmark/r014/crosscheck/cases.csv) · [水槽峰时与总量](artifacts/benchmark/r014/crosscheck/timing.csv)

## 第八轮发现

**三个峰的高度、脉宽和总入流相同，只把第一峰从 3.3 秒提前到 3.2 秒，两种坡比都从过阈变成未过阈。** 后两峰固定在 3.7 和 4.1 秒。最短三个间隔的 6 个工况在 0.3125 mm 追加检查中保持判断。这个例子不能用于估计真实冰湖的临界时间。

共扫描 31 个第一峰至第二峰间隔。两种坡比下有 22 对通过主筛查，其中 5 对结果不同，出现在 1.7 至 2.1 秒间每隔 0.1 秒的采样点。9 对至少一侧未通过筛查。按前一轮单峰流量设置的诊断规则在新间隔中答对 32/41，仍漏掉 9 道未过阈题。该量依赖单独模拟，仅用于解释过程。

[输入、对照与局限](artifacts/benchmark/r014/lead/README.md) · [逐题数值](artifacts/benchmark/r014/lead/cases.csv) · [间隔与坡比](artifacts/benchmark/r014/lead/pairs.csv)

## 第七轮发现

**多加一道前导波，后续的过水峰值反而可能降低。** 在一维模拟中，固定坝顶超高 180 mm、坡比 6∶1，让两道等高波峰分别出现在 2.5 和 2.9 秒。再在 0.6 秒加入一道同样的波。75、80、85 mm 三个峰高下，6.7 至 14 秒的最大正向单宽流量都从过阈变成未过阈。单独把双峰整体平移 1.9 秒，峰值几乎不变。这里的阈值为 0.1 L/s/m。

另对保持累计入流不变的 24 组波形分别交换峰距顺序、改变坡比。15 组的四种条件全部通过主筛查，只有 2 组完整复现上轮的结果，且其中一组是原基准。另有三组在初筛时仅 6∶1 且短间隔在前过阈，追加网格检查后三组均未完整保留。80 mm 删峰对照在 0.3125 mm 仍从 0.722 降至 0 L/s/m。坡面测点提示前导波留下的流向可能影响后续过程，但也有弱回流仍过阈的反例。流向诊断发生在预测截止之后，仅用于解释。本轮没有新增模型成绩。

[设计、数值与局限](artifacts/benchmark/r014/shape/README.md) · [逐组答案](artifacts/benchmark/r014/shape/quartets.csv) · [删峰对照](artifacts/benchmark/r014/shape/removals.csv) · [坡面流向](artifacts/benchmark/r014/shape/direction.csv)

## 24 组新峰距复核

**同样三个 80 mm 高峰，先后顺序何时重要？** 取相邻高峰之间的两个时间间隔 0.4 秒与 1.9 秒。坡比 3∶1 时，先短后长、先长后短都过阈。坡比 6∶1 时，仅先短后长过阈。这个四工况例子同时包含应改变和应保持的判断。

在[计算前确定输入的 24 组新峰距](artifacts/benchmark/r014/gaps/README.md)中，交换两个间隔的顺序有 45 对通过筛查，3 对改变判断。保持入口波形不变、改变坡比也有 45 对通过筛查，1 对改变判断。两类比较复用了同一批工况。此前“一秒内有两个高峰”的规则在新工况中仅命中 42/93，全部猜未过阈能命中 75/93。此处是模拟与规则检验，没有新增模型成绩。

[逐工况数值](artifacts/benchmark/r014/gaps/checks.csv) · [逐对结果](artifacts/benchmark/r014/gaps/pairs.csv) · [加密复核](artifacts/benchmark/r014/gaps/followup.csv)

## 第六轮发现

**同一张来波图，换一个迎水坡比，模型知道何时该改答案吗？** 保持坝顶超高 180 mm、坝顶宽度 240 mm，将迎水坡的水平与垂直之比从 3∶1 调至 6∶1。在两种低脉冲幅值下，各有 18 对通过四档网格和时间步长检查。每组 16 对应保持判断，2 对应从过阈改为未过阈。两组需要改答的高峰位置编码相同，其中零低脉冲组的两题仅相差整体平移，不能算作四个独立事件。

| 保持来波图不变 | 可比较 | 应改答 | 模型正确改答 | 两端都答对 |
|---|---:|---:|---:|---:|
| 低脉冲 0 mm，改变坡比 | 18 | 2 | 0 | 3 |
| 低脉冲 −20 mm，改变坡比 | 18 | 2 | 0 | 5 |

**分开检验读图和条件变化。** 两组基准波形共 40 题，允许事后选择两个入口时刻，最高仍只能答对 32 题。检查有无两个高峰相隔不足一秒，却能答对 40 题。改变坡比后，这条规则漏掉了需要改答的题。固定 SmolVLM-256M-Instruct 做强制二选一试测，在原始超高 180 mm 的 40 道基准题上，仅交换提示末尾 Yes 和 No 的顺序，答“是”就从 8 次变成 36 次。单个模型的表现不足以推断整个领域的能力。

**给出准确的峰位能解决问题吗？** 把图换成六个位置的幅值表，或直接列出三个高峰时刻。两种文字表示、两种选项顺序下的 320 次坡比预测全部回答“是”。每组两端都答对的数量增至 8/18，恰好等于恒答“是”，需要改答的题仍然全部漏掉。[文字与曲线对照](artifacts/benchmark/r014/six/text_scores.csv)

[计算与评分方法](artifacts/benchmark/r014/six/README.md) · [坡比对照](artifacts/benchmark/r014/six/slope_detail.csv) · [负向低脉冲复核](artifacts/benchmark/r014/six/repeat_results.csv) · [提示对照](artifacts/benchmark/r014/six/scores.csv)

## 第五轮发现

**两组新题通过了五级网格检查，但只读两个入口时刻就能八题全对。** 在新坝体的八组双重换序试验里，两组在 5 至 0.3125 mm 网格和减半时间步长下都保持相同的过阈判断。每组有四道题，只有原顺序未过阈。事后只看 0.6 秒和 2.0 秒的入口指令，任一个高于 35 mm 就猜过阈，八题全对。在 1.25 mm 的全部 32 题上，这条规则答对 27 题，全部猜过阈能答对 29 题。

这两组适合检验评测漏洞。若要证明模型确实用到了长时序，需要在新波形上检验两点规则失效的对照。

另核对了 [HR Wallingford 低越浪数据集](https://zenodo.org/records/1320821) 的 95 场记录。84 场可用于双通道信号筛查，5 场在三个分界设定下都保持低响应。因缺少可靠的检出限和同步入射波时序，不能标成确定的未过水样本。

[复算流程和筛选依据](artifacts/benchmark/r014/margin/README.md) · [逐组捷径检查](artifacts/benchmark/r014/margin/shortcuts.csv) · [水槽记录](artifacts/benchmark/r014/margin/hrw.csv)

## 同样再降低半米，结局会变吗？

在[现有的 18 个降阶模拟场景](artifacts/s5/scenario_catalog_v0.1.csv)中，取三组不同的有效入湖体积。每组只改变初始湖面高度，比较相对基准水位降低 1 米和 1.5 米时的结果。

| 有效入湖体积 | 降低 1 米 | 降低 1.5 米 | 判断应如何变化 |
|---|---|---|---|
| 60 万 m³ | 未漫顶 | 未漫顶 | 保持 |
| 80 万 m³ | 漫顶 | 未漫顶 | 改变 |
| 100 万 m³ | 漫顶 | 漫顶 | 保持 |

只有中间一组跨过了临界点。如果评测只挑这一组，模型每次都猜“降水位后结局会改变”也能得满分。因此，评测要同时检查模型**什么时候应该改答案，什么时候应该坚持原判断**。这组模拟用来说明评测设计，不能据此推算真实冰湖的降水位方案。

## 研究问题

第一阶段聚焦 **P2 湖内传播与坝前来波 → P3 坝顶过水**。入湖与涌浪生成提供初始条件，后续侵蚀和溃口演化不在本轮预测范围内。

| 问题 | 如何检验 |
|---|---|
| RQ1　历史观测增加了多少信息？ | 固定空间覆盖和观测截止时刻，比较最后一幅水面与多幅连续水面。 |
| RQ2　条件改变后，判断是否合理？ | 改变初始水位或来波次序，分别统计相同结局和相反结局的配对表现。 |
| RQ3　多早能可靠预测？ | 逐步延长可见观测，比较提前量、准确率和置信度与实际正确率的差距。 |
| RQ4　来波误差何时会改变结论？ | 用参考来波替换模型预测的来波，检查临界附近的漫顶误判能否得到纠正。 |

## 实验发现

**双波换序实验中，总体准确率会掩盖关键失误。** 在 10 mm 网格上交换两个脉冲的顺序，形成 240 对、480 道题。将未参与训练的波形组合留作测试。下表中，一对题的两侧都答对才计为一对正确。

| 随机森林可见的信息 | 单题准确率 | 相反结局，两侧都对 | 相同结局，两侧都对 |
|---|---:|---:|---:|
| 仅静态条件 | 84.4% | 0/33 | 186/207 |
| 静态条件和无序入口值 | **90.6%** | **0/33** | 201/207 |
| 静态条件和有序入口值 | 86.7% | 12/33 | 170/207 |

保留顺序后，模型能区分部分相反结局，但在相同结局上错得更多。网格加密到 2.5 mm 后，原来的 33 对中只有 5 对保持原方向。粗网格上的分数仅用于排查评测设计问题。

**五波实验中，只看相反结局也会误导。** 固定首尾和主峰，只交换第二与第四段。在 5 mm 网格上，我们事后选取了一条简单规则。第 2 秒的入口指令低于 20 mm 就预测流量过阈，否则预测不过阈。

| 相反结局，两侧都对 | 相同结局，两侧都对 | 全部单题答对 |
|---:|---:|---:|
| **94/94** | **0/266** | 454/720（63.1%） |

这条规则对每一对都给出一正一负。只保留相反结局时，读一个时刻就能拿满分。将网格从 5 mm 加密到 2.5 mm、1.25 mm，仍保持相反结局的配对从 94 对减至 71 对、60 对。第四轮补齐了其余 266 对在 2.5 mm 网格上的计算。

**参考答案也有不确定性。** 部分临界样题会随网格加密改变标签。独立水槽对照目前只支持部分波形和累计过水量核查，仍缺完整的未过水对照及有方向的瞬态流量记录。合成标签不能代替真实冰湖观测，漫顶也不等同于溃坝。

## 历史观测的作用

训练时，同时排除测试组的地形组合与波形组合。每个算例只预测一次，以下结果按 5 mm 网格的参考答案统计。

| 输入（均含静态条件） | 逻辑回归答对 / 720 | 随机森林答对 / 720 |
|---|---:|---:|
| 仅末幅水面 | 557 | 532 |
| 将末幅重复四次 | 490 | 512 |
| 按时间排列的四幅模拟水面 | 576 | 504 |
| 只加第 2 秒入口值 | 644 | 648 |

从一幅换成四幅，逻辑回归多答对 19 题，随机森林少答对 28 题。即使只重复同一幅，分数也会变。输入维度、特征权重和模型选择都会影响比较。**现有结果尚不能证明历史观测能稳定改善预测。**

我们还发现，第 2 秒只有六种可能的入口读数，恰好对应六条不同的完整指令。给定静态条件后，仅这个读数就能区分全部 720 个输入。能区分情景并不保证能预测结局。

**加密网格后，哪些结局变了？** 从 5 mm 到 2.5 mm，94 对相反结局中有 23 对转为同结局，另有 26 对从同结局转为相反结局。若只复算初筛命中的样本，就看不到后面这 26 对。[逐组复核与复现说明](artifacts/benchmark/r014/history/README.md)提供完整对照。

**尝试排除单点猜测。** 新增 60 组双重换序试验。5 mm 网格下，6 组无法靠任一固定时刻的入口值全答对。2.5 mm 下有 7 组，但两批没有重合。保留[全部复核结果](artifacts/benchmark/r014/history/swap_check.csv)，暂不把这些题纳入正式测试。

## 八道开发样题

开发样题只展示截至 6.7 秒的信息，预测此后至 14 秒内坝顶末端的单宽正向流量峰值是否超过 **0.1 L/s/m**。这个阈值只用于当前数值试验。

样题 01 和 05 的入口指令在 6.7 秒都为零，但末幅水面中，双方都有读数的 228 个区段里有 53 个高程相差至少 10 mm。如果从一个入口值直接换成多幅水面图，就无法判断收益来自空间覆盖还是观测历史。

为此，每道题准备了 8 种输入，分别为静态条件、第 2 秒入口值、入口末值、无序入口序列、有序入口序列、末幅水面、四幅水面和完整输入。可以用以下三项对照设计试测。

1. **末幅水面与四幅水面**，检验增加历史观测的作用。
2. **无序与有序入口序列**，检验时间顺序的作用。
3. **四幅水面与完整输入**，检验入口曲线还能提供多少信息。

64 份输入来自同一批 8 道题，不能当作 64 个独立样本。临界敏感样题单列，开发结果不用于模型排名。

## 仓库导航

本页和 R014 复现目录记录最新数值实验。旧任务跟踪表与仓库看板快照对应早期阶段。

| 想了解的内容 | 入口 |
|---|---|
| R014 第十二轮 | [模型与接入协议](artifacts/benchmark/r014/models/README.md) · [时序预测](artifacts/benchmark/r014/models/sequence_scores.csv) · [GPT 试测](artifacts/benchmark/r014/models/gpt_scores.csv) |
| R014 第十一轮 | [沿程记录](artifacts/benchmark/r014/stations/README.md) · [跨波形复核](artifacts/benchmark/r014/stations/overlaps.csv) · [模型结果](artifacts/benchmark/r014/stations/models.csv) |
| R014 第十轮 | [观测与改判](artifacts/benchmark/r014/update/README.md) · [逐题记录](artifacts/benchmark/r014/update/cases.csv) · [模型试测](artifacts/benchmark/r014/update/diagnostics.csv) |
| R014 第九轮 | [跨格式复算](artifacts/benchmark/r014/crosscheck/README.md) · [解析解](artifacts/benchmark/r014/crosscheck/verification.csv) · [水槽偏差](artifacts/benchmark/r014/crosscheck/timing.csv) |
| R014 第八轮 | [前导峰时刻](artifacts/benchmark/r014/lead/README.md) · [规则检查](artifacts/benchmark/r014/lead/scores.csv) · [短间隔复核](artifacts/benchmark/r014/lead/short_check.csv) |
| R014 第七轮 | [复算步骤](artifacts/benchmark/r014/shape/README.md) · [逐题检查](artifacts/benchmark/r014/shape/cases.csv) · [筛查汇总](artifacts/benchmark/r014/shape/summary.csv) |
| R014 第六轮 | [实验与复算](artifacts/benchmark/r014/six/README.md) · [逐组筛查](artifacts/benchmark/r014/six/audit.csv) · [改答与保持](artifacts/benchmark/r014/six/changes.csv) |
| R014 第五轮 | [复现方法](artifacts/benchmark/r014/margin/README.md) · [网格与超高](artifacts/benchmark/r014/margin/neighborhood.csv) · [新几何](artifacts/benchmark/r014/margin/rank_extended.csv) |
| R014 第四轮 | [操作说明](artifacts/benchmark/r014/history/README.md) · [分组得分](artifacts/benchmark/r014/history/scores.csv) · [逐题预测](artifacts/benchmark/r014/history/predictions.csv) · [64 份开发输入](artifacts/benchmark/r014/input_check/observations/) |
| 过程变量、执行与物理模块 | [变量与约束](artifacts/s1/README.md) · [执行流程](artifacts/s2/README.md) · [物理模块](artifacts/s3/README.md) |
| 模拟与对照 | [全过程可视化](artifacts/s4/README.md) · [场景库与临界搜索](artifacts/s5/README.md) · [高保真复核准备](artifacts/s6/README.md) |
| 工程与复现 | [过程代码](src/glof_pipeline/) · [脚本](scripts/) · [测试](tests/) · [研究看板](frontend/research-dashboard/README.md) |
| 早期设计与审计 | [R012 任务契约](artifacts/benchmark/R012_local_chain_task_contract_v0.1.md) · [审计记录](artifacts/benchmark/RESEARCH_AUDIT_20261209.md) · [旧资产索引](archive/legacy_scope/LEGACY_ASSET_INDEX.md) |

<details>
<summary>展开查看 P0—P4 的实现范围</summary>

| 阶段 | 过程 | 已有实现及限制 |
|---|---|---|
| P0 | 场景与入湖边界 | 记录源条件与环境约束，未求解移动质量体与水体的耦合。 |
| P1 | 初始涌浪 | 采用经验模型，受各自适用域限制。 |
| P2 | 湖内传播 | 径向模型与固定地形二维浅水模型输出水位、速度和时空场。 |
| P3 | 坝顶过水 | 降阶计算流量、体积、历时和漫顶状态。 |
| P4 | 侵蚀响应 | 进行区间与阈值筛查，尚未模拟完整溃口演化。 |

现有 P0—P4 降阶链和 P2 二维传播模型各自运行，尚未组成统一的二维全过程耦合系统。

</details>

## 快速开始

在仓库根目录使用 Python 3.10 或更高版本。以下命令检查当前检出版本的研究记录与代码。

```powershell
python -m pip install -e ".[solver,visualization,geospatial,r014]" Pillow==10.4.0
python scripts/r014_history_audit.py
python scripts/r014_round5.py
python scripts/r014_rank_stress.py
python scripts/r014_sparse_probe.py
python scripts/r014_six_audit.py
python scripts/r014_six_pixels.py
python scripts/r014_six_text_scores.py
python scripts/r014_gaps_audit.py
python scripts/r014_shape_audit.py
python scripts/r014_shape_probes.py
python scripts/r014_lead_audit.py
python scripts/r014_crosscheck_lab.py
python scripts/r014_crosscheck_audit.py
python scripts/r014_crosscheck_sampling.py
python scripts/r014_update.py
python scripts/r014_update_expand.py
python scripts/r014_update_audit.py
python scripts/r014_update_joint.py
python scripts/r014_stations_audit.py
python scripts/r014_stations_phase.py
python scripts/r014_stations_transfer.py
python scripts/r014_stations_recheck.py
python scripts/r014_stations_model.py
python scripts/r014_sequence.py
python scripts/r014_gpt.py
python scripts/r014_gpt_spot.py
python scripts/audit_research_state.py
python -m pytest -q --deselect=tests/test_bathymetry_intake.py::TestBathymetryIntake::test_build_is_deterministic
```

上面的命令排除一项需要外部测深数据的测试。未安装 PyTorch 时，时序网络的训练测试也会自动跳过。需要训练和重载权重时请额外安装 `torch==2.7.0`。要运行完整测试，请按 [Tsho Rolpa 测深记录](artifacts/s7/R028_Tsho_Rolpa_bathymetry_intake_v0.1.md)核对文件来源和 SHA-256，将原始文件放在 `data/raw/tsho_rolpa/topobathymetry/Bathymetry_TSHO_ROLPA_16MAY.csv`，再执行 `python -m pytest -q`。

如需浏览仓库自带的看板快照，可直接启动本地静态服务器。

```powershell
python -m http.server 4173 --bind 127.0.0.1 --directory frontend/research-dashboard/dist
```

在浏览器中打开 `http://127.0.0.1:4173/`。重新构建看板需安装 Codex Data App 构建环境，再运行 `python scripts/serve_research_dashboard.py`。
