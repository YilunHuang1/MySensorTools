# WLR-722Z 角度表

仓库附带一张[参考标定表](../config/calibration/Vanjee_722z_VA.csv)。每行对应一个通道，按 CH0 到 CH15 排列。第一列是垂直角，第二列是水平方位修正，单位均为度。文件应为无表头 CSV，包含 16 行、每行两个有限数值。

在 `packets_parse` 目录运行以下命令，检查参考表、比较设备表并显式选择设备表进行提取。

```bash
python3 analyze_calibration.py
python3 analyze_calibration.py config/calibration/Vanjee_722z_VA.csv device.csv
python3 extract_lidar_pcd.py capture.mcap --calibration device.csv -o output/xyzi
python3 extract_lidar_pcd_with_ts.py capture.mcap --calibration device.csv --save-pcd --output-dir output/timed
```

提取器将角度乘以 1000 并向零截断到整数毫度。水平角由包方位角叠加通道修正得到，完整坐标计算见[解码器](../src/core/decoder.py)。

表格格式通过检查仅说明可以解析。量化点云几何前请确认型号、通道顺序、标定来源和实际部署配置。表中偏移大小无法证明测量精度。Foxglove 离线转换可以用 `--calibration` 指定设备表，TypeScript 预览使用脚本内置值。
