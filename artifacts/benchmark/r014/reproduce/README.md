# R014 数值证据与复现索引

[返回研究问题](../../../../README.md) · [只读核查脚本](../../../../scripts/r014_evidence.py) · [试验代码](../../../../scripts/)

## 先按问题查证

- **RQ1 可预测性**　同波形库比较[整秒与加密采样](../stations/phase.csv)，改变候选库后看[逐对复核](../stations/overlaps.csv)与[共同读数](../stations/midpoint.csv)。候选对可能共享同一工况，不能当作独立事件。
- **RQ2 推理可靠性**　按 [parent 字段](../update/cases.csv)连接先后两题，用[候选的参考标签](../crosscheck/cases.csv)复算允许答案，根据[逐题预测](../update/predictions.csv)核对[末次读数规则](../update/scores.csv)的命中数。补读从截止前的存档中调取。独立作答的父子对不等于模型在同一段对话中修正了结论。
- **RQ3 错误形成与传播**　[阈值敏感性](../margin/README.md)、[前导峰时刻](../lead/README.md)和[参考稳定性](../crosscheck/README.md)约束将来的干预设计。这些物理对照没有替换模型给出的中间状态。

### 复核一条改判路径

坡比 3∶1。第 0 题初始四个候选兼有两种结局。第 2 题补读 3.25 秒的 68.28 mm 后，仍留下第一段间隔 400 和 500 ms 两种情况。再补读 3.20 秒，读到 40 mm 对应第 7 题的过阈，80 mm 对应第 8 题的未过阈。若改读 3.70 秒，两者都是 80 mm，第 13 题仍应保留判断。这里用到已知候选及其模拟结局，不能与无候选预测混合计分。

## 按轮次查原始材料

| 轮次 | 复算入口 |
|---|---|
| 01 | [水位记录](../observations.csv) · [网格复核](../refinement.csv) |
| 02 | [换序与筛查](../order/screen.csv) · [色散](../order/dispersion_scores.csv) |
| 03 | [五波对照](../transfer/counts.csv) · [简单规则](../transfer/shortcut.csv) · [末帧检查](../input_check/distinguishable.csv) |
| 04 | [操作说明](../history/README.md) · [分组得分](../history/scores.csv) · [逐题预测](../history/predictions.csv) · [64 份开发输入](../input_check/observations/) |
| 05 | [复现方法](../margin/README.md) · [网格与超高](../margin/neighborhood.csv) · [新几何](../margin/rank_extended.csv) |
| 06 | [实验与复算](../six/README.md) · [逐组筛查](../six/audit.csv) · [改答与保持](../six/changes.csv) |
| 07 | [复算步骤](../shape/README.md) · [逐题检查](../shape/cases.csv) · [筛查汇总](../shape/summary.csv) |
| 08 | [前导峰时刻](../lead/README.md) · [规则检查](../lead/scores.csv) · [短间隔复核](../lead/short_check.csv) |
| 09 | [跨格式复算](../crosscheck/README.md) · [解析解](../crosscheck/verification.csv) · [水槽偏差](../crosscheck/timing.csv) |
| 10 | [观测与改判](../update/README.md) · [逐题记录](../update/cases.csv) · [模型试测](../update/diagnostics.csv) |
| 11 | [沿程记录](../stations/README.md) · [跨波形复核](../stations/overlaps.csv) · [模型结果](../stations/models.csv) |
| 12 | [模型与接入协议](../models/README.md) · [时序预测](../models/sequence_scores.csv) · [GPT 试测](../models/gpt_scores.csv) |

## 运行方法

先执行 `python scripts/r014_evidence.py`。该入口只重算本页引用的汇总与一致性，范围为相容读数、候选结局、采样计数和文字主提示的判断类型（`primary_text`）。其中 `overclaim` 为证据不足时强行作答，`false_alarm` 和 `miss` 分别为误报与漏报，`abstention` 为可判时选择信息不足。下方是历次研究用的完整命令索引，包含读写数值结果的脚本。需要重建时请使用独立工作目录，并按各轮说明核对依赖与输入版本。模型调用和训练另需显式参数。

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

上面的命令排除一项需要外部测深数据的测试。未安装 PyTorch 时，时序网络的训练测试也会自动跳过。需要训练和重载权重时请额外安装 `torch==2.7.0`。要运行完整测试，请按 [Tsho Rolpa 测深记录](../../../../artifacts/s7/R028_Tsho_Rolpa_bathymetry_intake_v0.1.md)核对文件来源和 SHA-256，将原始文件放在 `data/raw/tsho_rolpa/topobathymetry/Bathymetry_TSHO_ROLPA_16MAY.csv`，再执行 `python -m pytest -q`。
