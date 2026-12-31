# UWB 测距清洗和轨迹动画

单独复制本目录即可处理内含 ROS CDR 或 Aorta FlatBuffers 消息的 MCAP。原始测距帧全量导出可用仓库中的 `uwb-csv`。本目录的 `mcap_to_csv.py` 应用清洗条件并计算坐标。

```bash
python3 -m pip install -r requirements.txt
python3 mcap_to_csv.py capture.mcap -o output/clean.csv
python3 visualization.py output/clean.csv -o output/charts --fps 20
```

转换默认逐行写出，旧的 `--stream` 仍可使用。`--flush-every 2000` 控制刷新间隔。只有成功写出有效记录才替换目标 CSV。输出不能指向输入录包。

## 可选的 config.ini

```ini
[parse]
topic = /uwb/data

[clean]
min_distance_m = 0.0
max_distance_m = 50.0
pos_confidence_min = 0
drop_zero_distance = false
angle_normalize = true
rssi_clip_min = -100
rssi_clip_max = 0
```

```bash
python3 mcap_to_csv.py capture.mcap -c config.ini -o output/filtered.csv
```

- `--topic` 优先于配置文件。短名 `/uwb/data` 也能匹配 `uwb/ranging`。出现歧义时传完整 Aorta 通道。
- `pos_confidence_min` 为 0 时不按置信度筛选。设为正数时去掉置信度缺失、非有限或低于阈值的记录。距离范围包含端点。
- 默认把角度归一化到 [0°, 360°)。原始距离或角度为空时尝试对应的滤波值。`device_id` 只反映路径中的历史标签，无法确认时为 `unknown`。
- `raw_x_m/raw_y_m` 和 `filtered_x_m/filtered_y_m` 为两组坐标，`z_m_est` 为距离乘俯仰角正弦的估计值。RSSI 统计使用裁剪后的读数，`rssi` 保存原序列。

## 轨迹图

`visualization.py` 需要两组完整且有限的 XY 列。默认写入 `trajectory_raw_vs_filtered.png` 和 `trajectory_anim.gif`，可用 `--gif` 改名、`--px-width` 和 `--px-height` 设置动画尺寸。`--animate` 还会显示可暂停和保存的交互窗口。GIF 每行一帧，大文件建议先截取需要查看的片段。只看静态散点图可用 `uwb-plot`。
