# R028 Tsho Rolpa 实测测深网格接入与求解器门控 v0.1

日期：2026-12-06

## 1. 目标

把2019年6,651个船载超声测深点转换为带CRS、NoData、插值距离、来源哈希和垂直语义的机器可读网格契约，同时判断它是否已经能够作为v0.3求解器的真实场址bathymetry。

结论是：相对测深网格预览已经可复现，但`solver_ready=false`。当前不能把它直接解释为绝对湖底高程或自然场址初始水深。

## 2. 来源与网格

- 来源：Tsho Rolpa 2019 bathymetry CSV；
- DOI：10.5285/8e483692-3b65-41d2-a7fd-5a3cd589a71c；
- SHA-256：`c30620f1b1c86457a82313d4a0baad13c05a7222e6a18aeffb63081e6ff30436`；
- 点数：6,651；
- 水平坐标：EPSG:32645；
- 原始`Elev(m)`范围：−117.35—0.19 m；
- 绝对垂直基准：未由CSV单独建立。

网格规则：

- 50 m方格，51×50，共2,550格；
- 仅在测点凸包内部插值；
- 8邻点反距离权重，幂次2；
- 最近实测点超过150 m的网格保留NoData；
- 455格有效，有效率17.84%；
- 有效格最近点距离中位数37.57 m、最大148.81 m；
- 网格相对值范围−117.33—−4.83 m。

较低有效格比例不是程序失败，而是对稀疏航线之外区域的保守拒绝。系统没有跨越大空白区域填满整个矩形，也没有用插值结果虚构岸线。

## 3. 求解器阻塞

四项阻塞被写入机器可读报告：

1. `absolute_vertical_datum_unresolved`；
2. `shoreline_polygon_and_wet_dry_mask_unresolved`；
3. `relative_zero_not_proven_to_equal_solver_initial_water_surface`；
4. `point_only_interpolation_not_harmonized_with_surface_dem`。

因此当前允许用途仅限：

- 相对bathymetry可视化；
- CRS、NoData和网格契约测试；
- 插值敏感性设计。

禁止用途包括：

- 绝对高程初始化；
- 自然湖泊危险性预测；
- Benchmark真值。

## 4. 产物

- `tsho_rolpa_relative_bathymetry_grid_v0.1.json`：网格值、NoData、插值配置、质量检查和内容哈希；
- `tsho_rolpa_relative_bathymetry_grid_v0.1.png`：相对网格和数值分布预览；
- `src/glof_pipeline/bathymetry_intake.py`：确定性读取、凸包门控、cKDTree邻点查询和IDW；
- `scripts/build_tsho_bathymetry_intake.py`：一键重建入口。

## 5. 下一步

1. 从数据说明或高分辨率DSM元数据中闭合绝对垂直基准；
2. 获取/构建湖岸线与水陆掩膜；
3. 将湖底测点与表面DSM在同一CRS和垂直基准下拼接；
4. 形成不同网格分辨率和插值方法的敏感性矩阵；
5. 只有上述门控通过后，才生成`TopographicShallowWater2DSolver`输入。

