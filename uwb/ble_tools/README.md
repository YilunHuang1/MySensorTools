# UWB 串口日志与 BLE 台架

整个目录可以单独复制。使用 Python 3.10+。仅做离线分析时，无需蓝牙适配器和 ROS。

## 根据已有 CSV 选择分析

```bash
python3 -m pip install -r requirements.txt
python3 analyze_angle_test6.py run.csv --output-dir output/angle
python3 analyze_angle_all.py run.csv repeat.csv --output-dir output/angles
python3 analyze_uwb_logs.py run.csv repeat.csv --output-dir output/summary
```

| 脚本 | 输入 | 输出 |
| --- | --- | --- |
| `analyze_angle_test6.py` | 一份含 `elapsed_s`、`angle_deg`、`distance_m` 的 CSV，文件名不限 | 角度变化、角速度、滚动离散程度和最大跳变 |
| `analyze_angle_all.py` | 一份或多份含 `elapsed_s`、`angle_deg` 的 CSV | 多组角度对比图和 `angle_stats_all.csv` |
| `analyze_uwb_logs.py` | 串口日志，另需 `distance_m`、`pitch_deg`、`fps`、`frame_gap_ms` | 距离、帧率、方向、帧间隔图和 `summary_stats.csv` |

相邻角度按最短方向计算。359° 到 1° 是向正方向变化 2°，覆盖弧为 2°。每帧绝对变化小于 1°、1° 到不足 5°、至少 5° 分三组，仅用于描述变化。分析要求至少两帧，时间不能倒退，且总时长为正。多文件中某项读取失败会报告路径，剩余数据仍可分析。见[帧率口径](README_FPS_LOGGING.md)。

## Linux 台架

BLE 外设通过 BlueZ 注册广播和 GATT 服务。手机作为中央设备连接、订阅 TX 通知、通过 RX 发送会话配置。台架通过串口与 UWB 模组交互。`iOS` 目录只保留 SDK 说明，需另备兼容的手机应用。

```bash
python3 run_uwb_ble.py --help
python3 deploy.py --help
```

实际运行需 BlueZ、dbus-python、PyGObject、pyserial 和可用的串口。确认台架已隔离且没有其他服务占用串口后，明确指定控制开关。以下为台架示例。

```bash
python3 run_uwb_ble.py --allow-device-control --port /dev/ttyUSB0 --csv-path logs/run.csv --summary-interval 3
```

`--no-csv` 关闭 CSV 记录。`start_uwb.sh` 转发参数给同一入口。`deploy.py --host <SSH别名>` 仅在远端新目录暂存运行文件并检查依赖，不会启动广播或停服务。直接复制目录的用法继续可用。
