# 独立工具目录清单

下面每一行都是可单独复制的使用单位。Python 工具统一在复制后的文件夹执行
`python3 -m pip install -r requirements.txt`，然后运行入口脚本。
在仓库根目录执行 `python3 tools.py list` 可以按用途反查脚本路径。`python3 tools.py run 工具名` 显示对应脚本的帮助。

| 复制文件夹 | 入口示例 |
|---|---|
| `common` | `parse_mcap_log.py` |
| `camera` | `capture_stereo_isp.py` |
| `camera/distortion` | `stereo_intrinsic.py` |
| `camera/eeprom` | `parse_eeprom.py` |
| `camera/isp_json` | `compare_json.py old.json new.json` |
| `imu/mcap_analysis` | `analyze_imu_mcap.py` |
| `imu/vibration` | `analyze_vibration.py` |
| `infrared/raw_tools` | `IrConverter.py` |
| `infrared/ir_qr_bench` | `ir_qr_bench.py` |
| `lidar/realtime_check` | `lidar_realtime_check.py` |
| `lidar/packets_parse` | `extract_lidar_pcd.py` |
| `lidar/packets_parse/foxglove` | `mcap_add_lidar_points.py` |
| `uwb/ble_tools` | `analyze_angle_all.py` |
| `uwb/desai_ble` | `run_uwb_ble.py` |
| `uwb/smoke_test` | `uwb_smoke_test.py` |
| `uwb/truth_value_analysis` | `mcap_to_csv_cdr_correct.py` |
| `uwb/mcap_tools/vis_ansys` | `mcap_to_csv.py` |
| `uwb/mcap_tools/uwb_data_b1_b2_compare` | `mcap_to_csv_cdr_correct.py` |
| `uwb/rosbag_tools` | `uwb.py` |
| `uwb/vendor_compare` | `main_analysis.py` |
| `uwb/visualization` | `plot_uwb_csv.py` |
| `docs/codex_sensor_skills/imu-mcap-analysis/scripts` | `analyze_imu_mcap.py` |

- `lidar/packets_parse` 的 `scripts`、`src`、`config` 属于一个完整工具，需一起复制；`foxglove` 则也可单独复制。
- `imu/imu_reg_tools` 本来就是独立 C++ 工具，按其 README 编译，无 Python 安装要求。
- `uwb/bench_control` 保留旧版 ROS 台架脚本。
- `driver_reference` 是历史源码参考，iOS 目录仅有 SDK 说明。
- BLE 广播需要 Linux 的 BlueZ、dbus-python、PyGObject；只有图表分析时不需要这些硬件运行条件。
- PCD 交互窗口可选装 Open3D；PNG 导出不需要。
- 包含共享模块的工具已内置所需 `sensor_tools` 文件，请连同子目录复制，不需要自行打包或同步。

## 维护副本

[工具清单](../tools.json)的每项对应一个复制目录。`commands` 注册常用入口，`compatibility` 保留历史脚本名。
`modules` 指定从根目录 `sensor_tools` 同步哪些模块，`copies` 列出其他目标文件和来源。

- 在根目录用 `python3 tools.py sync` 只读检查。输出按「副本 ← 维护源」显示差异，存在差异时退出码为 1。
- 确认维护源正确后，用 `python3 tools.py sync --write` 更新副本。新增或变更工具后运行 `python3 -m pytest -q` 验证复制目录。
- IMU 分析脚本在技能目录的副本随主脚本更新。两个 UWB 原始导出入口共享同一实现和同一套字段。Foxglove 的标定 CSV 从雷达主标定目录同步，测试还会核对 TypeScript 预览脚本中的角度表。
