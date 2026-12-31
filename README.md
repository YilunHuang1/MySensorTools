# MySensorTools

用于机器人传感器录包分析、标定检查、台架测试和设备诊断。支持从整个仓库查找工具，也可以只把需要的文件夹复制到设备。

**[离线网页版手册](docs/TOOLS_GUIDE.html)**　双击本地的 `docs/TOOLS_GUIDE.html` 即可打开，支持按传感器和运行位置组合筛选。按 `/` 搜索，点击「复制命令」可复制一条完整示例。在 GitHub 上可用文件页的下载按钮单独保存 HTML，无需安装依赖或启动服务。

**[43 个工具中文使用手册（Markdown）](docs/TOOLS_GUIDE.md)**　按任务查找工具，查看运行位置、输入输出和脚本路径。

[通用工具](docs/TOOLS_GUIDE.md#通用工具) · [相机与 ISP](docs/TOOLS_GUIDE.md#相机与-isp) · [IMU](docs/TOOLS_GUIDE.md#imu) · [红外](docs/TOOLS_GUIDE.md#红外) · [激光雷达](docs/TOOLS_GUIDE.md#激光雷达) · [UWB](docs/TOOLS_GUIDE.md#uwb)

## 从仓库查找和运行

使用 Python 3.10 或更新版本。在仓库根目录执行以下命令即可查看清单和检查副本，这两项只用标准库。

```bash
python3 tools.py list
python3 tools.py list 雷达
python3 tools.py list uwb
python3 tools.py sync
```

每行都给出工具名、用途和实际脚本路径。`run` 后只给工具名会显示帮助，避免误启动采集。运行脚本前安装对应文件夹的依赖，经常跨传感器分析时可在虚拟环境里一次安装根目录的 `requirements.txt`。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 tools.py run imu
python3 tools.py run imu topics capture.mcap
python3 tools.py run imu analyze capture.mcap --topics /imu_raw,/lidar_imu
python3 tools.py run logs capture.mcap -o output/logs
```

`tools.py` 使用当前 Python 解释器，保留工作目录、脚本参数和退出码。可以从数据目录通过绝对路径调用它。在机器人或台架上使用前，请先核对[运行位置和环境准备](docs/TOOLS_GUIDE.md#先选运行位置)。

## 按任务选工具

| 要完成的工作 | 推荐入口 | 如何选择 |
| --- | --- | --- |
| 整理问题和日志 | `case`、`logs` | 创建排查模板，按话题导出 MCAP 日志 |
| IMU 时序与振动 | `imu`、`imu-vibration` | 先看话题和样本时序，再按窗口对比时域与频谱。寄存器工具见 [Linux C++ 说明](imu/imu_reg_tools/README.md) |
| 雷达包与点云 | `lidar-check`、`lidar-xyzi`、`lidar-pcd` | 检查录包、导出普通 XYZI、保留逐点时间。再用 `pcd-quality` 或 `pcd-view` [检查帧](lidar/packets_parse/README.md) |
| 相机标定和参数 | `camera-intrinsics`、`camera-ring`、`camera-fisheye`、`camera-blur`、`isp-diff` | 按镜头模型选择畸变工具，ISP 对比可加 `--summary` 只看计数 |
| 红外图像 | `ir-export`、`ir-raw`、`ir-tag` | 分别处理 MCAP、单帧 RAW、标记检测。离线检测显式传 `--mcap` |
| UWB 测距记录 | `uwb-csv`、`uwb-clean`、`uwb-plot` | 保留测距帧并计算 XY，或先[按置信度和距离过滤](uwb/mcap_tools/vis_ansys/README.md)，再绘图 |
| UWB 台架分析 | `uwb-batch`、`uwb-truth`、`uwb-report` | 分别用于批量误差汇总、[按真值生成逐文件报告](uwb/truth_value_analysis/README.md)、按历史版本标签对比 |
| UWB 串口日志 | `uwb-angle`、`uwb-angles`、`uwb-logs` | [单组角度、多组角度、距离和帧率](uwb/ble_tools/README.md)。输入为串口 CSV |
| 设备检查 | `uwb-smoke`、`camera-capture`、`lidar-check` | 先核对设备端 Aorta 环境和采集范围。无数据或检查未完成时不能判为硬件通过 |

MCAP 离线读取支持内嵌 ROS CDR 和 Aorta FlatBuffers/BFBS，无需本机安装 ROS。多个通道匹配同一短名时，请传录包中的完整 Aorta 话题。消息源时间、发布时间和录制时间分别保留，测量单位以数据源为准。

## 只复制一个工具

按[独立目录清单](docs/INDEPENDENT_TOOLS.md)复制整个文件夹，保留其中的 `sensor_tools`、配置、标定和子目录。以 `uwb/smoke_test` 为例，在复制后的目录中执行以下命令即可查看选项。

```bash
python3 -m pip install -r requirements.txt
python3 uwb_smoke_test.py --help
```

设备端无需仓库根目录或额外打包。旧 ROS 台架保留在 `uwb/bench_control`。`driver_reference`、历史标定表和 SDK 说明仅供对照。红外台架使用 Python 源码，已有的历史可执行文件未随源码重新构建。

## 维护和验证

修改中文手册或工具清单后，运行 `python3 docs/build_guide.py` 更新 [HTML 手册](docs/TOOLS_GUIDE.html) 的正文。脚本只用 Python 标准库，保留页面中的样式和交互代码。`python3 docs/build_guide.py --check` 只检查是否同步，仓库测试也会执行这项检查。

[tools.json](tools.json) 记录入口、依赖模块、兼容脚本和副本来源。共享模块统一修改根目录的 [sensor_tools](sensor_tools)，其余文件按清单中 `copies` 指向的源文件修改。先检查差异，确认后写回。写回仅更新清单内的副本，保留其他文件。

```bash
python3 tools.py sync
python3 tools.py sync --write
python3 tools.py sync
python3 -m pip install -r requirements.txt "pytest>=8" "flatbuffers>=24"
python3 -m pytest -q
# 在 Linux 使用模拟设备验证 IMU 工具
bash imu/imu_reg_tools/tests/run_linux.sh
```

[自动检查](.github/workflows/tests.yml)覆盖副本、独立目录启动、合成录包、数据处理与 Linux 模拟设备。实际设备状态和验收阈值需另行确认。历史验证范围见[迁移记录](docs/AORTA_MIGRATION_STATUS.md)。请将原始录包、设备配置、日志和生成报告留在本地。
