# 万集 WLR-722Z 录包与点云

将整个 `packets_parse` 目录复制到分析机，保留 `config`、`src`、`scripts` 和 `sensor_tools`。下列命令从本目录运行，使用 Python 3.10+。如果在仓库根目录操作，可以用 `python3 tools.py list 雷达` 查到每个脚本的统一入口。

```bash
python3 -m pip install -r requirements.txt
python3 scripts/check_sequence.py capture.mcap
python3 extract_lidar_pcd.py capture.mcap --max-frames 3 -o output/xyzi
python3 visualize_pcd.py --pcd-dir output/xyzi --output output/first.png
```

`scripts/extract.py --mcap capture.mcap -o output/xyzi` 与 `extract_lidar_pcd.py` 共用实现。默认话题为 `/lidar_packets`，有多个发布组时用 `--topic` 指定完整通道。录包首尾可能截断一圈，序号不连续也可能来自校验失败、记录范围或重组问题。

## 按分析目的选择

| 需要 | 使用方法 | 注意事项 |
| --- | --- | --- |
| 快速查看几何与强度 | `extract_lidar_pcd.py` | 四列 XYZI，按帧中首个有效点云包所属消息的发布时间命名 |
| 逐点时序或驱动对比 | `extract_lidar_pcd_with_ts.py` | 默认输出帧时间 CSV。加 `--save-pcd` 生成含 `timestamp` 的点云 |
| 检查角度表 | `analyze_calibration.py` | 汇总 16 行角度参数，支持指定多张表，见[校准说明](docs/CALIBRATION.md) |
| 浏览一帧 | `visualize_pcd.py` | 默认首个可用帧，可显式指定帧号。保存 PNG 使用 Matplotlib，交互查看可选 Open3D |
| 合并或格式转换 | `point_cloud_tools.py` | 使用 XYZI，不携带逐点时间和其他扩展字段。合并不做运动补偿或坐标系配准 |
| 追加可视化通道 | [Foxglove 预览](foxglove/README.md) | 另存 MCAP，保留源记录。预览时间用于显示 |

## 检查时间与点云质量

```bash
python3 extract_lidar_pcd_with_ts.py capture.mcap --mode new_driver --save-pcd --output-dir output/timed
python3 timestamp_utils.py output/timed/new_driver
python3 analyze_pcd_quality.py output/timed/new_driver --expected-hz 5
python3 visualize_pcd.py 2 --pcd-dir output/timed/new_driver --output output/frame2.png
```

这里的 5 Hz 是示例，需按实际配置修改。`timestamp_utils.py` 默认按帧号检查文件名时间，可看出时间倒退。仅需按时间浏览时加 `--order time`。要检查帧内时间和相邻帧首尾点，请使用提取脚本生成的 CSV。质量工具的距离、强度和帧间隔统计受场景与配置影响，不能独立判定设备健康。

[时间范围与模式对比](README_TIMESTAMP_RANGE.md)说明如何筛选硬件源时间、对齐不同模式及解释未匹配帧。

## 合并与导出

```bash
python3 point_cloud_tools.py merge_downsample --pcd-dir output/xyzi --voxel-size 0.05 --output output/merged.pcd
python3 point_cloud_tools.py export output/merged.pcd --format las --output output/merged.las
```

`merge` 保留所有有限坐标。`merge_downsample` 在每个体素内保留采集顺序中的首点，边长单位为米。可同时传 `--start` 和 `--end` 指定帧号范围。导出格式有 `xyz`、`ply`、`las` 和 `pcd_ascii`。请给不同录包选择不同的输出目录。

## 数据包与坐标

原始消息可能包含多个子包，单个子包也可能跨消息。共享读取器先重组字节流，再区分点云、IMU 和故障包。点云包共 80 字节，以下偏移从零开始，多字节整数按小端读取。

| 字节区间 | 字段 |
| --- | --- |
| 0–5 | 包头 `EE FF`、版本、诊断和数据类型，点云类型为 0 |
| 6–15 | 日期时间和微秒部分 |
| 16–17 | 方位角，步长 0.01° |
| 18–65 | 16 个通道，每个通道 2 字节距离和 1 字节反射强度，距离步长 0.002 m |
| 66–75 | 状态和保留字段，74–75 为序号 |
| 76–79 | 前 76 字节的 CRC32/MPEG-2 校验值 |

[解码器](src/core/decoder.py)叠加通道水平修正和包方位角，再应用垂直角与光心偏移。忽略光心项时，水平投影长度为 `距离 × cos(垂直角)`，X、Y 分别乘水平角的正弦和余弦。与实机点云比较前还需核对部署标定、过滤和坐标变换。
