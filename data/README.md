# Data

本目录仅作为本地数据入口。大型 DEM、遥感、网格、仿真缓存和视频默认不提交 Git。数据文件需通过来源清单或下载脚本重建。

Tsho Rolpa 第二案例的小型开放数据子集可用以下命令重建：

```powershell
python scripts/download_tsho_rolpa_open_data.py
```

默认数据进入 `data/raw/tsho_rolpa/`，受 `.gitignore` 排除。下载器只取总量小于 10 MB 的 bathymetry、投影和溃口过程线文件，并校验字节数与 SHA-256；5 GB 级 TIFF 不会默认下载。来源、许可和哈希见 `artifacts/s7/tsho_rolpa_source_manifest_v0.1.json`。
