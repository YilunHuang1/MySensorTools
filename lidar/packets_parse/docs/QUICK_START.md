# 从录包导出点云

在 `packets_parse` 目录下，用 Python 3.10+ 运行以下命令。将 `capture.mcap` 换成实际录包路径。

```bash
python3 -m pip install -r requirements.txt
python3 extract_lidar_pcd.py capture.mcap --max-frames 3 -o output/xyzi
python3 visualize_pcd.py --pcd-dir output/xyzi --output output/first.png
```

需要逐点时间时，按[时间范围与模式对比](../README_TIMESTAMP_RANGE.md)选择源时间窗口。校准和合并导出见[工具说明](../README.md)。
