# Source Code

`glof_pipeline` 是 S2 最小软件闭环：

- `types.py`：统一 `ModuleResult`、运行上下文和阶段状态；
- `base.py`：可替换过程模块接口；
- `toy_modules.py`：P0—P4 确定性模拟模块；
- `executor.py`：顺序执行、失败传播、逐阶段落盘与统一时间快照；
- `provenance.py`：时间与 Git 版本记录；
- `serialization.py`：稳定序列化和内容哈希；
- `cli.py`：命令行入口。

模拟模块只用于验证软件架构，不是物理预测模型。
