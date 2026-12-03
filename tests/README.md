# Tests

运行全部测试：

```powershell
python -m unittest discover -s tests -v
```

S2 测试覆盖端到端执行、模块替换、上游失败传播、逐阶段产物和 provenance 完整性。

S3 测试覆盖 P1—P4 公式、适用域、方向性、状态语义与连续驱动；R013 测试进一步覆盖湖面降低反事实的最小性、跨阶段方向一致性和执行场景 Schema 校验。当前预期为 37 项全部通过。
