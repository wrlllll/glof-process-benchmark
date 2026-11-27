# S2：最小软件闭环

日期：2026-11-27  
状态：已完成 v0.1

## 完成内容

1. 统一 `ModuleResult`，包含状态、实际输入、输出、不确定性、适用域、provenance、警告和运行时间；
2. 建立 P0—P4 可替换模块接口；
3. 实现五个确定性 toy 模块，用于验证软件连接而非物理预测；
4. 建立顺序执行器和上游失败传播；
5. 每个阶段独立保存 JSON 结果；
6. 保存场景输入、运行 manifest、输入哈希、Git 版本和模块依赖；
7. 将 P2/P3 时序转为可视化可读取的统一物理时间快照；
8. 建立端到端、模块替换、失败传播和 provenance 四项自动测试。

## 运行

```powershell
python scripts/run_s2_demo.py
```

输出默认写入：

```text
simulation_runs/<scenario_id>/<run_id>/
├── scenario_input.json
├── run_manifest.json
├── stages/
│   ├── P0.json
│   ├── P1.json
│   ├── P2.json
│   ├── P3.json
│   └── P4.json
└── snapshots/
    └── process_timeline.json
```

## 测试

```powershell
python -m unittest discover -s tests -v
```

当前结果：4/4 测试通过。

## 默认演示结果

- 场景：`PALCACOCHA_TOY_001`；
- P0—P4：全部成功；
- 漫顶状态：`pulse_overtopping`；
- 侵蚀状态：`local_erosion`；
- 是否形成溃口：`false`；
- 统一时间快照：25 帧。

这些数值由明确标注的 toy 方程产生，只用于验证数据通路、状态逻辑和可视化接口，不能作为 Palcacocha 的物理预测或 Benchmark 高可信标签。

## 下一步

进入 S3，优先把 P3 toy 模块替换为有文献依据的漫顶计算适配器，同时保持 P0、P1、P2、P4 接口不变，以验证“模型替换而流程无需重写”的核心主张。
