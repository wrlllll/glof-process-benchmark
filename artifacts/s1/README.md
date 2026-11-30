# S1：过程知识与数据规范 v0.1

日期：2026-11-27

## 文件

- `process_variables_v0.1.csv`：P0—P4 过程变量字典；
- `process_states_v0.1.yaml`：状态、允许转换、约束和失败码；
- `model_registry_v0.1.yaml`：首版候选模型及其输入、输出、适用域和证据；
- `scenario_schema_v0.1.json`：场景对象的 JSON Schema；
- `examples/scenario_valid_minimal.json`：可以通过结构和语义检查的演示场景；
- `examples/invalid/invalid_cases.json`：五类非法场景的变异测试；
- `../../scripts/validate_s1.py`：自动校验脚本。

当前变量字典共 67 项，包含 P1 所需的质量体几何/物性输入、P2 的传播距离与坝前波参数，以及 P4 的坝料抗蚀参数、侵蚀深度区间和失稳阈值状态。新增字段仍属于 v0.1 场景接口，不等同于已获得现场观测。

## 校验

在项目根目录运行：

```powershell
python scripts/validate_s1.py
```

脚本检查：

1. 变量 ID、阶段覆盖和必要字段；
2. YAML 状态规范和模型注册表的基本一致性；
3. 合法场景是否通过 JSON Schema 和语义约束；
4. 五种非法场景能否被正确拒绝。

## 当前边界

这是用于启动实现的 v0.1，不是最终领域标准。示例场景中的数值是软件结构测试值，明确标记为 `synthetic`、`assumed` 或 `exploratory`，不得作为 Palcacocha 的观测真值或高可信物理标签。

下一轮需要结合原始论文和领域专家意见，重点复核：

- 初始涌浪经验关系的无量纲定义与适用范围；
- 坝前水位/流速过程线的空间取值方式及参数化闭合误差；
- 瞬变涌浪漫顶的计算方法；
- 坝体材料、埋冰和侵蚀等级的证据边界；
- 各阶段时间零点、坐标系和网格转换规范。
