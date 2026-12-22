# R014 第十二轮 · GPT 与三种时序模型接入

## 任务和固定训练设置

**候选证据筛选**沿用第十轮的 28 条文字和 28 条图表主提示。复用原始图形与文本，四个候选的模拟结局在题中给出。以一次性只读 Codex CLI 调用 GPT，模型只回答 Yes、No 或 Unknown。禁用工具和联网搜索，仅用题目和初始图片，若出现工具事件、响应缺失或格式异常则终止并保留已完成的记录。每题使用独立临时目录和上下文。输入摘要与前轮一致，评分在完整收集后进行。记录的是请求模型与 CLI 版本，后台快照不可见。与此前比较候选词分数的评分接口不同。

**时序预测**使用第四轮原有 720 条开发记录和划分。输入为 0 至 6.7 秒每 0.1 秒一次的 68 个入口水位值，以及坝顶超高、迎水坡比、坝顶宽度和湖床隆起高度。预测后续峰值流量是否超过 0.1 L/s/m。沿用 5 mm 网格标签训练，固定预测再按 2.5 mm 标签评分。后者没有用于选轮次或调参。相邻两题交换两段来波次序。

按几何留出 8 折、按波族留出 3 折、同时留出 24 折。同时留出时，训练集剔除测试几何或测试波族的全部记录，测试集只取二者交集。每条记录在每种划分、每个种子下均由未见该记录的模型预测一次。归一化系数只由训练折估计。三种模型均使用 16 维时间表示，拼接静态条件，32 维隐藏层，二分类头。LSTM 一层，Transformer 使用单时刻 token、学习位置向量和两头编码层，二者均在编码后每四步均值池化。[PatchTST 论文](https://arxiv.org/abs/2211.14730)的单通道分类改编使用长度 8、步长 4 的重叠时间片，尾部复制最后读数 4 次，得到 17 个时间片，使用共享嵌入、位置向量和两头编码层。此处只输入一个动态通道，未检验多通道独立编码的收益。

训练固定为 CPU 单线程、全批量 AdamW、学习率 0.003、权重衰减 0.01、60 轮、梯度范数上限 1、无 dropout，种子为 1404、1405、1406。对相同入口波形复用单次编码，损失仍按每条工况分别计算。主结果为三个种子的折外预测概率均值，阈值 0.5。保留逐种子分数。仅有三个波族和八组几何，不据此排名或用于预警。

## 实际接入与结果

初版训练设置见[方案提交](https://github.com/wrlllll/glof-process-benchmark/commit/f9f0162)。首次逐题命令的事件解析将 CLI 的 error 类型提示当成了工具调用，未取用这些响应。适配后要求仅一次成功完成、唯一有效的最终 JSON、无工具事件。中间的提示及错误事件合计保存在 notices，不代表工具使用次数。未完成的请求直接失败，可从上次完整写入的位置恢复。

**GPT 主试测采用分组协议。** 为控制逐题调用开销，改为文字 28 题共用一次上下文，图表 28 题共用另一次上下文。每个问题的文本及图片摘要与第十轮主提示逐一核对，汇总请求的摘要另存。模型能够看到同组其他题，不能将其当作 56 次独立试验。请求 gpt-6.2-sol，Codex CLI 0.179.0，推理强度 low，限定 JSON 答案。文字、图表各答对 28/28，包括两版各 12 题信息不足。每版的 11 组应改判和 15 组应保持对照都前后正确。题目已提供模拟结果。该分数只支持相容行筛选的结论，不能按此前的独立上下文首词得分协议排名。

[逐题回答](gpt.csv) · [分类和更新得分](gpt_scores.csv) · [独立图表抽查](gpt_spot.csv)。抽查在观察到分组成绩后增加，编号 2、7、8 共用同一个 3.25 秒读数，分别是父题及两个不同后续读数的子题。三次独立调用依次回答 Unknown、Yes、No，均正确。抽查不代替完整逐题复测。

### 时序预测

三种结构在本地用 PyTorch 2.7.0 CPU 训练。共 315 个训练折实例，19,440 个逐种子留出概率均由重新加载的权重复算核对。三种网络共用几何条件和入口水位，不读取模拟输出、水面图或后验工况编号。每列的分母均为 720。左三列采用训练所用的 5 mm 标签，右两列按 2.5 mm 参考重评双留出的相同预测。

|模型|留出几何|留出波族|双留出|双留出细网格|细网格相反结局两题均对 / 97|
|---|---:|---:|---:|---:|---:|
|LSTM|673|610|610|585|35|
|Transformer|661|587|588|563|34|
|PatchTST 分类改编|659|605|591|566|37|
|逻辑回归|684|655|653|632|53|
|随机森林|687|659|648|629|52|

后两行来自第四轮的 [ordered 对照](../history/scores.csv) 与[固定预测复核](../history/fixed_predictions_2p5.csv)。同样使用有序的 68 个入口值和静态条件。新增模型在这些开发数据上未超过简单基线。三个深度模型均为小型从头训练的分类器，未做预训练或按测试成绩选型。只有六种不同的入口波形，扩充几何和超高不会增加波形的独立样本数。双留出的几何和波族均不在对应训练折中，仍属于同一合成试验体系。

[各划分、种子及 Brier 分数](sequence_scores.csv) · [LSTM 概率](lstm.csv) · [Transformer 概率](transformer.csv) · [PatchTST 概率](patchtst.csv)。fold 为从零开始的折号，g、w、F_mm 和 order 为几何编号、波族编号、超高和次序。每行 p1404、p1405、p1406 为三个独立训练结果。mixed 和 same 统计相反和相同结局的两道题均正确的对数。

## 运行方式

仓库根目录，参考环境 Python 3.12。离线汇总不发起 GPT 调用，也不要求模型权重。若希望训练并执行所有网络测试，额外安装 PyTorch。

```bash
python -m pip install -e ".[r014]" Pillow==10.4.0
python scripts/r014_sequence.py
python scripts/r014_gpt.py
python scripts/r014_gpt_spot.py
python -m pytest -q tests/test_r014_models.py
```

从头训练并验证所有权重，用新的输出目录保留原归档。完成后最后一条命令会重新加载 315 个权重并与留出预测比对。

```bash
python -m pip install torch==2.7.0
python scripts/r014_sequence.py --train --dest runs/sequence --weights runs/weights
python scripts/r014_sequence_predict.py runs/weights --dest runs/sequence
```

单个模型推理使用 `python scripts/r014_sequence_predict.py runs/weights/lstm_both_0_1404.pt --input samples.json`。输入为对象数组，每个对象有 inlet_mm（按时序的 68 个值）、freeboard_mm、horizontal_per_vertical、crest_m、sill_m。模型是开发折权重，输出未经校准，不能用于实地判断。只加载可信来源的权重。

### 真实 GPT 调用

以下命令需已登录的 Codex CLI，并会消耗模型额度。仅传入公开基准题及必要附件。分组、独立和抽查分别用不同目录。逐题模式默认一次只提交一道题，完整评测需要 56 次调用。可用 --limit 限制本次新请求数，后续用相同参数续跑。指定其他模型时使用 --model 和新的 --dest。

```bash
python scripts/r014_gpt.py --live --grouped --dest runs/grouped
python scripts/r014_gpt_spot.py --live --dest runs/check
python scripts/r014_gpt.py --live --limit 2 --dest runs/single
```

### 后续服务器接口

```bash
python scripts/r014_model_io.py runs/inference
python scripts/r014_model_io.py runs/scored --answers answers.jsonl --model model-name
```

第一条只导出 requests.jsonl 和 28 张 PNG。各行 id 为文本及可选 RGB 像素的摘要，text 是题目，image 是相对文件名或 null。请独立推理，只把文本及对应图像送入模型。第二条在本地按 id 回收 56 行回答，顺序不限，每行仅 id 与 answer 两个字段。answer 区分大小写，只接受 Yes、No、Unknown。拒绝缺漏、重复和陌生 ID。未部署服务器模型。
