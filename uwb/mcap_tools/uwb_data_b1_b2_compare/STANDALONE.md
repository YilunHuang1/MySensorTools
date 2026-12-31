# 批量误差与版本对比

复制整个目录，保留 `sensor_tools`。使用 Python 3.10+，在本目录运行以下命令。

```bash
python3 -m pip install -r requirements.txt
python3 batch_mcap_analysis.py /path/to/mcaps --output-dir output/batch
python3 mcap_to_csv_cdr_correct.py capture.mcap -o output/sample_corrected.csv
python3 uwb_analysis_visualization_latest.py output/sample_corrected.csv --output-dir output/plots
```

- 批量误差汇总读取输入目录第一层的 `距离_角度_高度_序号.mcap`，例如 `50_30_25_0.mcap`。前三项依次为 cm、度、cm。优先使用滤波值，输出逐帧差值和统计表。高度由测距与俯仰角估算。
- 单文件 CSV 导出与真值分析目录使用相同的转换器。历史脚本名保留，支持 ROS CDR 和 Aorta MCAP。
- 版本报告接受单个 CSV，也会在给定目录下递归查找 `*_corrected.csv`。分组依据明确的历史路径标签，未知标签单列。角度采用圆统计，缺少独立真值时只比较测量分布。`--animate` 额外导出轨迹 GIF。
