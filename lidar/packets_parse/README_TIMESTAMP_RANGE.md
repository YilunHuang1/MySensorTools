# 雷达时间范围与模式对比

在 `packets_parse` 目录执行，输入为包含雷达原始包的 MCAP。将示例时间改为录包实际覆盖的雷达源时间。

```bash
python3 extract_lidar_pcd_with_ts.py capture.mcap \
  --mode new_driver --start 1789000000.25 --end 1789000005.25 \
  --save-pcd --binary --output-dir output/window
```

- `--start` 和 `--end` 成对传入，单位为 Unix 秒，包含两个端点。省略两项则分析整段录包。
- 先从原始包解析硬件时间，再筛选包。该窗口不按 MCAP 录制时间索引跳转。通道偏移可能让单点时间略超出包时间范围，窗口首尾可能只有部分扫描。
- `output/window/new_driver/frame_timestamps_new_driver.csv` 记录帧首尾时间、点数和部分帧标记。`--save-pcd` 额外保存点云，`--binary` 控制其编码。逐点时间为 float64 秒，精度受浮点表示限制。
- 无效返回默认写入 NaN，可用 `--invalid-points zero` 或 `--invalid-points drop`。比较驱动时需保持相同策略、标定、录包和范围。

| 模式 | 时间模型 |
| --- | --- |
| `new_driver`（默认） | 包时间对应最后一个通道，按通道相对偏移回推各点时间 |
| `per_packet` | 使用包时间加通道偏移，保留历史对比口径 |
| `driver_original` | 旧模型按固定 200 ms 估算帧起始时间，可能出现倒退 |

```bash
python3 extract_lidar_pcd_with_ts.py capture.mcap --mode new_driver --output-dir output/compare
python3 extract_lidar_pcd_with_ts.py capture.mcap --mode per_packet --output-dir output/compare
python3 compare_timestamp_modes.py \
  output/compare/new_driver/frame_timestamps_new_driver.csv \
  output/compare/per_packet/frame_timestamps_per_packet.csv \
  --max-alignment-ms 50 --output output/compare/alignment.json
```

对齐仅接受点数相同、非部分帧且在时间容差内双向唯一的匹配。重复候选和不匹配帧计入未匹配数。即使时间吻合，也要结合原始包核对是否来自同一圈。`extract_with_timestamp_range_example.py` 保留旧入口，转发相同参数。
