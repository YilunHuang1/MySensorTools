# 飞睿与全迹 UWB 数据对比

本目录可单独复制。适用于历史静态、遮挡和动态台架场景。使用 Python 3.10+，将数据根目录换成实际路径。

```bash
python3 -m pip install -r requirements.txt
python3 main_analysis.py --data-dir /path/to/data --output-dir output/vendors
python3 verify_quanji_1_2m_static.py /path/to/quanji.csv --original-json output/vendors/analysis_results.json --output-dir output/recheck
```

## 输入约定

- 数据根目录下分别放置 `feirui_test` 和 `quanji_test`。两家数据都需有有效样本。静态场景按[加载器](uwb_data_analyzer.py)中的文件名匹配，动态场景额外识别 `active_*` 记录。运行时检查实际加载的场景和记录数。
- 全迹数据使用这套历史台架的 +60° 安装修正。用于新设备前需核实安装角、坐标轴、测试距离和测量单位。
- 对比结果反映当前数据及脚本内的场景与评分假设。请按相同测试条件复核结果，避免把局部数据评分作为硬件验收结论。

## 输出

主程序保存 `analysis_results.json`、`analysis_report.txt` 和分析图。`--no-plots` 可跳过保存图表，`--no-report` 可跳过综合报告。`run_analysis.sh` 转发同一组参数。

全迹 1.2 m 单场景工具读取原始 CSV，`--original-json` 可选。结果写入 `quanji_1_2m_static_recheck.json` 和 `plots` 目录。
