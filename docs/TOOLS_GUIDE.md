# MySensorTools 中文使用手册

需要筛选工具或复制命令时，可直接双击本地 [TOOLS_GUIDE.html](TOOLS_GUIDE.html)。在 GitHub 上请先下载该文件。网页可单独离线使用，运行命令仍需要对应的脚本和环境。

本手册覆盖[工具清单](../tools.json)中的 43 个命令。先按手里的数据或要做的检查选工具，再看每节第一行的运行位置。首次使用请先看[运行位置和环境准备](#先选运行位置)。点击脚本路径可查看源码，用 `Ctrl+F` 或 `⌘F` 可直接搜命令名、话题名或输出文件名。

## 按传感器查找

| 分类 | 要做的事 | 直接跳到命令 |
| --- | --- | --- |
| [通用](#通用工具) · 2 | 提取日志、整理现场材料 | [`logs`](#logs-导出设备日志) · [`case`](#case-建立问题排查目录) |
| [相机与 ISP](#相机与-isp) · 8 | 机器人采集、批量检查内参 | [`camera-capture`](#camera-capture-采集双目图像和-isp-状态) · [`camera-intrinsics`](#camera-intrinsics-汇总双目标定内参) |
| | 针孔、鱼眼、示例图、曝光估算 | [`camera-ring`](#camera-ring-查看针孔镜头去畸变区域) · [`camera-fisheye`](#camera-fisheye-查看鱼眼镜头去畸变区域) · [`camera-demo`](#camera-demo-运行内置畸变示例) · [`camera-blur`](#camera-blur-估算运动模糊与曝光上限) |
| | 解析 EEPROM、比较 ISP 参数 | [`camera-eeprom`](#camera-eeprom-解析模组-eeprom-转储) · [`isp-diff`](#isp-diff-比较两份-isp-参数) |
| [IMU](#imu) · 2 | 查异常和关联日志、比较振动 | [`imu`](#imu-检查-imu-样本并关联日志) · [`imu-vibration`](#imu-vibration-比较不同工况的振动) |
| [红外](#红外) · 3 | 从录包导图、读取单帧 RAW、评估 AprilTag 检出 | [`ir-export`](#ir-export-从录包导出红外灰度帧) · [`ir-raw`](#ir-raw-还原单帧-raw-图像) · [`ir-tag`](#ir-tag-统计红外-apriltag-检出率) |
| [激光雷达](#激光雷达) · 11 | 查在线数据与录包、包序号、角度表 | [`lidar-check`](#lidar-check-检查点云和原始包) · [`lidar-sequence`](#lidar-sequence-核对包序号和方位角) · [`lidar-calibration`](#lidar-calibration-核对通道角度表) |
| | 导出普通点云、逐点时间、对比时间模型 | [`lidar-xyzi`](#lidar-xyzi-快速导出普通点云) · [`lidar-pcd`](#lidar-pcd-导出逐点时间和帧时间表) · [`lidar-compare`](#lidar-compare-比较不同时间戳模型) |
| | 看帧间隔、质量、预览、合并或转换 | [`pcd-time`](#pcd-time-从文件名检查帧间隔) · [`pcd-quality`](#pcd-quality-统计点云质量和帧率) · [`pcd-view`](#pcd-view-预览指定帧并导出图片) · [`pcd-convert`](#pcd-convert-合并降采样和转换点云) |
| | 在 MCAP 副本追加 Foxglove 点云 | [`lidar-foxglove`](#lidar-foxglove-给录包追加预览点云) |
| [UWB](#uwb) · 17 | 在线冒烟、部署 BLE、启动测距、监听德赛串口 | [`uwb-smoke`](#uwb-smoke-检查固件连接和测距) · [`uwb-deploy`](#uwb-deploy-从电脑部署-ble-台架工具) · [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架) · [`uwb-desai`](#uwb-desai-监听德赛模组串口) |
| | 单组角度、多组角度、距离与帧率 | [`uwb-angle`](#uwb-angle-分析一次测距的角度变化) · [`uwb-angles`](#uwb-angles-对比多轮角度稳定性) · [`uwb-logs`](#uwb-logs-对比串口距离和帧率) |
| | 全量导出、条件清洗、追加衍生话题 | [`uwb-csv`](#uwb-csv-全量导出测距记录) · [`uwb-clean`](#uwb-clean-按条件筛选测距并汇总信号) · [`uwb-derive`](#uwb-derive-给录包追加距离和角度加速度) |
| | 静态图、轨迹动画、历史版本对比 | [`uwb-plot`](#uwb-plot-绘制二维或三维轨迹) · [`uwb-animation`](#uwb-animation-对照原始与滤波轨迹动画) · [`uwb-report`](#uwb-report-按历史版本标签对比测距) |
| | 批量误差、逐文件真值报告 | [`uwb-batch`](#uwb-batch-批量计算距离角度和高度偏差) · [`uwb-truth`](#uwb-truth-按高度筛选并生成逐文件真值报告) |
| | 供应商横向比较、全迹 1.2 m 复核 | [`uwb-vendors`](#uwb-vendors-比较飞睿和全迹数据) · [`uwb-static`](#uwb-static-复核全迹静态记录) |

## 先选运行位置

43 个工具中，36 个只需本地数据，2 个既能离线分析也能在线采集。其余 5 个涉及机器人、远程部署或串口台架。下表按运行方式列出，`uwb-smoke` 的两种模式分别说明。

| 运行位置 | 适用工具 | 开始前确认 |
| --- | --- | --- |
| **本地电脑** | 标注为本地的离线工具 | 输入文件在当前电脑可读。分析 MCAP 无需连接机器人或安装 ROS |
| **本地发起，写入远端** | [`uwb-deploy`](#uwb-deploy-从电脑部署-ble-台架工具) | 已配置目标机 SSH 别名，明确要部署的设备和新目录 |
| **本地或机器人** | [`ir-tag`](#ir-tag-统计红外-apriltag-检出率)、[`lidar-check`](#lidar-check-检查点云和原始包) | 读取已有录包时传 `--mcap`。在线采集时省略它，并在能访问相应话题的机器人板卡运行 |
| **机器人在线** | [`camera-capture`](#camera-capture-采集双目图像和-isp-状态)、[`uwb-smoke`](#uwb-smoke-检查固件连接和测距) 的 `online` 模式 | 确认设备上的 Aorta 命令、部署环境和目标传感器服务可用 |
| **隔离台架** | [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架)、[`uwb-desai`](#uwb-desai-监听德赛模组串口)、[`uwb-smoke`](#uwb-smoke-检查固件连接和测距) 的 `standalone` 模式 | 运行端须直接连接目标串口。先确认没有生产服务或其他进程读写该串口。主动控制和被动监听的区别见各工具说明 |

### 在本地使用整个仓库

以下示例使用 Python 3.10+ 和 macOS / Linux 终端。在仓库根目录执行。已有虚拟环境时直接激活即可。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 tools.py list
python3 tools.py list 雷达
python3 tools.py run imu
python3 tools.py run imu analyze --help
```

- `run` 后只给工具名会显示帮助。执行任务需带上输入或选项。子命令的选项可以继续用 `--help` 查看。
- 示例中的 `data/` 代表你自己的数据目录，`output/` 代表结果目录。把示例文件名、时间、话题、尺寸、单位和串口换成实际值。含空格的路径用双引号包起来。每轮建议使用新输出目录，避免覆盖旧结果。
- 相对路径通常从执行命令的当前目录算起。`imu-vibration` 配置中的路径从 JSON 所在目录算起，`camera-intrinsics` 在标定文件旁边写结果。
- 无图形桌面时可以先运行 `export MPLBACKEND=Agg`，画图时指定输出路径。需要交互式点云窗口时可选装 Open3D。

### 在机器人或单独复制的目录使用

按[独立目录清单](INDEPENDENT_TOOLS.md)复制整个工具目录，保留 `sensor_tools`、配置和脚本子目录。在目标机进入复制后的目录，安装该目录自己的依赖。以 `uwb/smoke_test` 为例。

```bash
python3 -m pip install -r requirements.txt
python3 uwb_smoke_test.py --help
```

本手册统一给出从仓库根目录运行的命令。只复制目录时，把 `python3 tools.py run 工具名` 换成 `python3 入口脚本.py`，后面的参数保持原样。Markdown 手册每节顶部和离线网页详情底部都标有脚本路径。雷达序号检查需保留 `scripts/check_sequence.py` 的相对子目录。直接运行脚本时请带上示例参数，查看帮助时显式加 `--help`。自动显示帮助是仓库入口提供的功能。

在线工具优先使用部署环境里的 `aorta`、`aorta-record`，也会查找 `/app/aorta/bin`。如存在 `/app/script/env.sh`，调用时会加载它。特殊部署可通过 `AORTA_ENV_SCRIPT`、`AORTA_CLI`、`AORTA_RECORDER` 指定路径。根据实际话题可见性选择 X5 或 S100 等板卡，保留设备已部署的会话配置。

### 读录包和报告时先看这三项

1. **通道**　先用 `python3 tools.py run imu topics data/robot.mcap` 查看全部通道。支持内嵌 ROS CDR、Aorta FlatBuffers/BFBS 和 JSON。`/uwb/data` 可匹配 `uwb/ranging`，X5、S100 的 `vlog` 也兼容 `vlog_batch`。短名匹配多个通道时，用工具对应的话题参数指定录包中的完整通道，如 `aorta/default/pub/uwb/ranging`。
2. **时间和单位**　传感器源时间、MCAP 发布时间和录制时间可能不同。定位跨传感器事件前先确认时钟基准。示例中的 5 Hz、曝光参数和测量单位均需按实际采集配置核对。
3. **状态**　`camera-capture`、`lidar-check`、`uwb-smoke` 的检查结果用 `PASS`、`FAIL`、`INCOMPLETE` 表示，通常对应退出码 0、1、2。命令参数错误也可能返回 2，请结合终端提示和报告判断。其他工具成功写出文件仅说明完成处理。

## 通用工具

### logs 导出设备日志

**本地电脑** · [`common/parse_mcap_log.py`](../common/parse_mcap_log.py) · [回到索引](#按传感器查找)

- **功能与场景**　把 MCAP 里的设备日志转成文本。需要按时间查故障、搜索模块名或对照两块板卡时使用。
- **输入**　含 `/x5/vlog` 或 `/s100/vlog` 的 MCAP。自定义通道时用 `--topic 话题=文件名`，可重复指定，会替换默认映射。
- **输出**　`output/logs/` 下按实际有数据的话题生成 `x5_vlog.txt`、`s100_vlog.txt`，终端列出每个话题的条数。完全没有匹配日志时返回错误。

```bash
python3 tools.py run logs data/robot.mcap -o output/logs
```

### case 建立问题排查目录

**本地电脑** · [`common/create_debug_case.py`](../common/create_debug_case.py) · [回到索引](#按传感器查找)

- **功能与场景**　将同一问题的录包、日志和截图整理到一个事件目录，生成问题记录和排查模板，适合现场资料归档。
- **输入**　一个或多个文件或目录，目录会递归扫描。可加 `--time` 记录北京时间、`--symptom` 写现象。不同输入中的同名资料需先分开或改名。
- **输出**　`debug_cases/imu_review/` 下的 `issue.yaml`、`data/`、`screenshots/` 和 `reports/triage.md`。默认使用符号链接，要独立带走数据时加 `--copy`。已有同名案例默认拒绝写入。

```bash
python3 tools.py run case data/robot.mcap --case-id imu_review --symptom "静止时加速度突变"
```

## 相机与 ISP

### camera-capture 采集双目图像和 ISP 状态

**机器人在线** · [`camera/capture_stereo_isp.py`](../camera/capture_stereo_isp.py) · [回到索引](#按传感器查找)

- **功能与场景**　排查左右目缺帧、ISP 参数或相机配置。保存一段双目数据和当时可读的配置，逐话题核对实际消息数。
- **输入**　可访问双目话题的 Aorta 环境。`review` 采集左右目 H.265，默认 `isp` 增加四分之一尺寸 NV12、ISP 状态和相机信息，`full` 再请求更多分辨率和编码。配置目录默认 `/app/stereo/config`。
- **输出**　`/tmp/stereo_check/时间_标签_模式/` 中的 `stereo.mcap`、`metadata/manifest.json`、`metadata/record.log`、可读取的配置副本及 `metadata/SHA256SUMS.txt`。先查 `message_counts` 和 `missing_topics`，再看 `missing_config_files`。缺少请求的话题会标记为 `INCOMPLETE`。缺少配置文件会单独列出，采集通过后仍需核对。

```bash
python3 tools.py run camera-capture --mode isp --duration 5 --label bench --output-root /tmp/stereo_check
```

只复制 `camera/` 时，在该目录执行同一任务。

```bash
python3 capture_stereo_isp.py --mode isp --duration 5 --label bench --output-root /tmp/stereo_check
```

### camera-intrinsics 汇总双目标定内参

**本地电脑** · [`camera/distortion/stereo_intrinsic.py`](../camera/distortion/stereo_intrinsic.py) · [回到索引](#按传感器查找)

- **功能与场景**　批量比较左右目焦距、主点相对图像中心的偏差和畸变曲线，筛选需要复核的模组。
- **输入**　`--input` 可指定一份双目标定 YAML，或包含多份 `.yaml`、`.yml` 的目录。目录只扫描当前层。支持旧版左右目矩阵和 `cameras[]` 结构。
- **输出**　标定文件所在目录的 `distortion_analysis_时间/`，包含 `calibration_analysis.csv` 和畸变曲线图。终端列出偏差较大的文件。某份文件解析失败时应同时检查失败清单。

```bash
python3 tools.py run camera-intrinsics --input data/pinhole.yaml
```

### camera-ring 查看针孔镜头去畸变区域

**本地电脑** · [`camera/distortion/visualize_distortion_ring.py`](../camera/distortion/visualize_distortion_ring.py) · [回到索引](#按传感器查找)

- **功能与场景**　查看针孔镜头去畸变后哪些边缘像素可用，便于评估黑边和裁剪范围。
- **输入**　径向切向模型 `radial_tangential` 的 YAML 或标定文本，须包含图像尺寸、内参和对应畸变参数。
- **输出**　`output/pinhole/` 下每个相机一张 `相机标签_Distortion_Ring.png`。白色表示映射到原图的区域，黑色表示超出原图的区域。

```bash
python3 tools.py run camera-ring data/pinhole.yaml -o output/pinhole
```

### camera-fisheye 查看鱼眼镜头去畸变区域

**本地电脑** · [`camera/distortion/visualize_distortion_ring_fisheye.py`](../camera/distortion/visualize_distortion_ring_fisheye.py) · [回到索引](#按传感器查找)

- **功能与场景**　使用鱼眼投影检查大视场镜头校正后的有效区域。先核对标定模型，避免误用针孔参数。
- **输入**　`equidistant` 鱼眼标定 YAML 或对应的标定文本，包含图像尺寸、内参及四个鱼眼畸变系数。
- **输出**　`output/fisheye/` 下每个相机一张 `相机标签_Fisheye_Distortion_Ring.png`。它展示重映射覆盖范围，实际标定误差还需用独立数据评估。

```bash
python3 tools.py run camera-fisheye data/fisheye.yaml -o output/fisheye
```

### camera-demo 运行内置畸变示例

**本地电脑** · [`camera/distortion/visualize_distortion_ring_test.py`](../camera/distortion/visualize_distortion_ring_test.py) · [回到索引](#按传感器查找)

- **功能与场景**　手里还没有标定文件时，先确认图像处理环境可用，熟悉掩膜和网格图的样子。
- **输入**　使用脚本内置的历史 CAM0、CAM1 参数，只需指定输出目录。
- **输出**　`output/demo/` 下的 `CAM0_mask.png`、`CAM0_grid.png` 及 CAM1 的对应两图。评估当前设备时请用 [`camera-ring`](#camera-ring-查看针孔镜头去畸变区域) 或 [`camera-fisheye`](#camera-fisheye-查看鱼眼镜头去畸变区域) 读取实测标定。

```bash
python3 tools.py run camera-demo --output-dir output/demo
```

### camera-blur 估算运动模糊与曝光上限

**本地电脑** · [`camera/distortion/motion_blur_calculator.py`](../camera/distortion/motion_blur_calculator.py) · [回到索引](#按传感器查找)

- **功能与场景**　估算机器人转头或目标横向运动时，指定曝光会产生多长的拖影。下面两行分别演示旋转和横移，可任选一行。
- **输入**　水平分辨率 `--width`、水平视场角 `--hfov`（度）、曝光毫秒数、允许模糊像素数。运动条件选角速度（度/秒），或同时给出横向速度（米/秒）与距离（米）。
- **输出**　终端打印模糊像素数和估算曝光上限（毫秒）。采用均匀角像素密度近似，速度为零时运动项给出的上限为 `inf`。

```bash
python3 tools.py run camera-blur --width 1920 --hfov 96.8 --angular-speed-dps 60 --exposure-ms 5 --max-blur-px 3
python3 tools.py run camera-blur --width 1920 --hfov 96.8 --speed-mps 1 --distance-m 2 --exposure-ms 5 --max-blur-px 3
```

### camera-eeprom 解析模组 EEPROM 转储

**本地电脑** · [`camera/eeprom/parse_eeprom.py`](../camera/eeprom/parse_eeprom.py) · [回到索引](#按传感器查找)

- **功能与场景**　查看已导出的 SC230AI 双目模组 EEPROM 头部和候选序列号。命令直接读文本，无需接入 I²C。
- **输入**　包含 `0xXX` 字节或纯十六进制的文本，至少 33 字节。`--file`、`--hex`、`--interactive` 三选一。`--sn-offset` 默认 395，需核对供应商布局。
- **输出**　终端打印首字节、32 字节头、候选 SN 的十六进制和可打印字符。`heuristic_printable_run` 表示根据可打印字符推测，`not_found` 表示未找到。

```bash
python3 tools.py run camera-eeprom --file data/eeprom.txt
```

### isp-diff 比较两份 ISP 参数

**本地电脑** · [`camera/isp_json/compare_json.py`](../camera/isp_json/compare_json.py) · [回到索引](#按传感器查找)

- **功能与场景**　核对调参前后哪些字段或数组元素发生变化。下面的示例使用仓库自带的两份历史样例，可直接运行。
- **输入**　两份顶层为对象的 JSON，先旧后新。`--limit 10` 展示前十处并统计全部差异，`--summary` 只看总数。
- **输出**　终端显示新增、删除、修改的字段路径及新旧值。发现差异时仍可正常退出，应查看报告内容判断参数变化。

```bash
python3 tools.py run isp-diff camera/isp_json/sc230ai_tuning_0912.json camera/isp_json/sc230ai_tuning_0930.json --limit 10
```

## IMU

### imu 检查 IMU 样本并关联日志

**本地电脑** · [`imu/mcap_analysis/analyze_imu_mcap.py`](../imu/mcap_analysis/analyze_imu_mcap.py) · [回到索引](#按传感器查找)

- **功能与场景**　怀疑加速度突变、异常值或需要对齐故障时刻时，先用 `topics` 查话题，再用 `analyze` 统计加速度模长，或用 `logs` 单独筛选日志。
- **输入**　MCAP 和逗号分隔的话题名。`--start`、`--end` 按北京时间筛选 MCAP 录制时间，含开始、不含结束。也可传 `--center "2026-01-01 12:00:00.000" --window-seconds 2`，查看中心前后各 2 秒。日期需换成实际故障时间。
- **输出**　终端显示通道、消息数、样本数、模长分位数、超界计数 `bad_count` 和关联日志。`--min-norm` 与 `--max-norm` 默认 0.1 和 50，沿用数据源单位。不同 IMU 需先核对单位再解释超界数。

```bash
python3 tools.py run imu topics data/robot.mcap
python3 tools.py run imu analyze data/robot.mcap --topics /imu_raw,/lidar_imu --no-include-logs
python3 tools.py run imu logs data/robot.mcap --log-topics /x5/vlog,/s100/vlog --log-limit 20
```

### imu-vibration 比较不同工况的振动

**本地电脑** · [`imu/vibration/analyze_vibration.py`](../imu/vibration/analyze_vibration.py) · [回到索引](#按传感器查找)

- **功能与场景**　对比减振垫、安装方式或不同动作下的振动强度和主要频率。每个条件可选多段时间，脚本分段做 FFT 后在共同频率范围内平均。
- **输入**　MCAP 或 ROS 2 bag 目录，以及工况 JSON。`starts` 使用录制时间的 Unix 秒，`--duration` 是每段时长。每段至少四个样本且时间戳不能重复。`--gyro-unit` 可选 `dps`、`rad/s`，`--accel-unit` 可选 `g`、`m/s^2`，只标注单位，不做换算。
- **输出**　`output/vibration/` 下的 `vibration_stats.csv`、`vibration_time_domain.png`、`vibration_fft.png`、`vibration_stats_bar.png`。优先用 `1_No_Pad` 作基准，没有该名称时用 JSON 第一组。

将下面的示例保存为 `data/windows.json`。两份录包放在该 JSON 旁边，起始时间替换为各自录包内的实际时间。

```json
{
  "baseline": {"path": "before.mcap", "starts": [1700000000.2, 1700000010.5]},
  "with_pad": {"path": "after.mcap", "starts": [1700000060.0, 1700000070.0]}
}
```

```bash
python3 tools.py run imu-vibration --config data/windows.json --duration 1.5 \
  --topic imu_raw --gyro-unit dps --accel-unit g --output-dir output/vibration
```

## 红外

### ir-export 从录包导出红外灰度帧

**本地电脑** · [`infrared/raw_tools/IrConverter.py`](../infrared/raw_tools/IrConverter.py) · [回到索引](#按传感器查找)

- **功能与场景**　逐帧检查曝光、反光、遮挡和标记可见性，也可用时间索引定位某一张图。
- **输入**　含原始图像的 MCAP，默认话题 `/infrared_camera/image_raw`，用 `--topic` 更换。默认最多 100 帧。仅有 H.265 码流时不能直接按 RAW 解码。
- **输出**　`output/ir/` 下的 `frame_序号_时间戳.png` 和 `frames.csv`。清单列出源时间、录制时间、编码和尺寸。源时间缺失时回退到发布时间。

```bash
python3 tools.py run ir-export data/infrared.mcap --max-frames 20 --output-dir output/ir
```

### ir-raw 还原单帧 RAW 图像

**本地电脑** · [`infrared/raw_tools/read_local_raw.py`](../infrared/raw_tools/read_local_raw.py) · [回到索引](#按传感器查找)

- **功能与场景**　拿到传感器导出的单帧二进制文件时，核对行对齐、像素格式和成像效果。
- **输入**　单帧 RAW、实际宽高和编码。支持 `mono8`、`yuyv`、`uyvy`、`nv12`、`rgb8`、`bgr8`。有行填充时用 `--step` 指定含填充的每行字节数。示例是紧密排列的 1536 × 1160 单通道图。
- **输出**　`output/raw/ir.png`。文件长度不匹配时先检查编码、行跨度和帧数，不要靠截断文件凑尺寸。

```bash
python3 tools.py run ir-raw data/ir.raw --width 1536 --height 1160 --encoding mono8 --output-dir output/raw
```

### ir-tag 统计红外 AprilTag 检出率

**本地电脑或机器人在线** · [`infrared/ir_qr_bench/ir_qr_bench.py`](../infrared/ir_qr_bench/ir_qr_bench.py) · [回到索引](#按传感器查找)

- **功能与场景**　比较不同光照、距离或曝光下目标标记的可见性，定位漏检帧。只处理 `tagCircle21h7`，不控制补光或相机开关。
- **输入**　离线传 `--mcap`，在线从 `/infrared_camera/image_raw` 录制。默认目标 ID 为 2，判定余量 `decision_margin` 至少 50，最多分析 1000 帧。`--tag` 只为输出目录命名，目标编号用 `--target-tag-id`。
- **输出**　`--image-save-dir` 下新建带时间和标签的子目录，内有 `frames.csv`、`report.json`。可选保存 `failed/`、`annotated/`，在线还保留 `capture.mcap`。检出率为通过目标 ID 和余量条件的帧数除以已分析帧数。工具不设硬件验收阈值。

**本地读取录包**，保留未检出帧和标注图。

```bash
python3 tools.py run ir-tag --mcap data/infrared.mcap --target-tag-id 2 --margin-threshold 50 \
  --save-failed-frames --save-annotated --image-save-dir output/ir_tag
```

**机器人在线采集**，在完整仓库根目录运行以下命令。

```bash
python3 tools.py run ir-tag --duration 5 --tag bench --image-save-dir /tmp/ir_check
```

只复制 `infrared/ir_qr_bench/` 时，在该目录改用下面的命令。

```bash
python3 ir_qr_bench.py --duration 5 --tag bench --image-save-dir /tmp/ir_check
```

若需位姿，成对提供 `--calibration` 和 `--tag-size`。标定中需要 `infrared` 相机，尺寸须与图像一致，标签边长按检测器定义用米填写。输出表示标记在相机坐标系中的位姿，推算机器人相对充电桩的位姿还需要外参与桩体几何关系。

## 激光雷达

先辨别录包内容。一个雷达包可能跨多条 MCAP 消息，原始包工具会先重组再检查。只有 `/lidar_points` 时可直接用 `lidar-check --mode pc2`。有万集 WLR-722Z 原始包 `/lidar_packets` 时，才能重组子包、查序号或再次生成 PCD。快速看形状选 `lidar-xyzi`，研究逐点时间选 `lidar-pcd`。

### lidar-check 检查点云和原始包

**本地电脑或机器人在线** · [`lidar/realtime_check/lidar_realtime_check.py`](../lidar/realtime_check/lidar_realtime_check.py) · [回到索引](#按传感器查找)

- **功能与场景**　排查点云无输出、CRC 校验异常、序号不连续或时间倒退。`pc2` 只看点云，`raw` 只看原始包，默认 `both` 同时检查两者。
- **输入**　离线指定 `--mcap`，在线指定采集秒数 `--timeout`。需要改通道时用 `--points-topic`、`--packets-topic`。`--max-frames` 默认限制解码 10 帧点云，对原始包检查量没有限制。
- **输出**　终端打印 JSON，`--output` 同时保存报告。重点看 `status`、`pointcloud_frames`、`raw_point_packets`、`crc_failures` 和 `sequence_discontinuities`。CRC 失败、点云时间倒退或已检查的点云全部无有效点时返回 `FAIL`。若无这些异常但缺少所选数据流，则返回 `INCOMPLETE`。单凭序号不连续无法判定 UDP 丢包。

**本地检查只有原始包的录包**

```bash
python3 tools.py run lidar-check --mcap data/lidar.mcap --mode raw --output output/lidar/check.json
```

**机器人在线检查两路数据**，在完整仓库根目录运行以下命令。临时录包会在检查结束后清理。

```bash
python3 tools.py run lidar-check --mode both --timeout 5 --output /tmp/lidar-check.json
```

只复制 `lidar/realtime_check/` 时，在该目录改用下面的命令。

```bash
python3 lidar_realtime_check.py --mode both --timeout 5 --output /tmp/lidar-check.json
```

另有 `--mode udp`，它在接收机上独占绑定 `--udp-port`（默认 3001），只统计收到的包数和字节数。仅用于空闲测试端口，不能与 `--mcap` 合用。

### lidar-sequence 核对包序号和方位角

**本地电脑** · [`lidar/packets_parse/scripts/check_sequence.py`](../lidar/packets_parse/scripts/check_sequence.py) · [回到索引](#按传感器查找)

- **功能与场景**　检查扫描边界异常。先排除 CRC 错误包，再定位序号重复、前跳、回退和连续两个包都靠近 360° 的位置。
- **输入**　含原始包的 MCAP。`--resolution 60` 表示方位角步长 0.60°，1.20° 的数据改用 `120`。
- **输出**　终端显示排除的坏包数、有效包数、各类异常总数及前 20 个示例位置。只有统计结果，不生成点云。

```bash
python3 tools.py run lidar-sequence data/lidar.mcap --resolution 60
```

### lidar-calibration 核对通道角度表

**本地电脑** · [`lidar/packets_parse/analyze_calibration.py`](../lidar/packets_parse/analyze_calibration.py) · [回到索引](#按传感器查找)

- **功能与场景**　点云几何异常或更换雷达后，先核对通道顺序和角度范围。可在同一命令后依次列出多张表进行对照。
- **输入**　无表头 CSV，16 行对应 CH0 至 CH15，分别为垂直角和水平修正角，单位为度。示例使用仓库[参考表](../lidar/packets_parse/config/calibration/Vanjee_722z_VA.csv)。
- **输出**　终端列出逐通道参数、垂直角范围和水平偏移范围。做定量测量时还需确认设备实际标定表。

```bash
python3 tools.py run lidar-calibration lidar/packets_parse/config/calibration/Vanjee_722z_VA.csv
```

### lidar-xyzi 快速导出普通点云

**本地电脑** · [`lidar/packets_parse/extract_lidar_pcd.py`](../lidar/packets_parse/extract_lidar_pcd.py) · [回到索引](#按传感器查找)

- **功能与场景**　快速预览场景几何、障碍物轮廓和反射强度，后续可接 `pcd-view` 或 `pcd-convert`。
- **输入**　原始包 MCAP。可用 `--calibration` 指定设备角度表。示例限制前三帧，删除 `--max-frames 3` 可处理整个录包。
- **输出**　`output/xyzi/` 中的 `frame_帧号_秒.pcd`，字段为 `x y z intensity`。文件名取帧内首个有效点云包所在消息的发布时间。首尾可能只有部分扫描。

```bash
python3 tools.py run lidar-xyzi data/lidar.mcap --max-frames 3 -o output/xyzi
```

### lidar-pcd 导出逐点时间和帧时间表

**本地电脑** · [`lidar/packets_parse/extract_lidar_pcd_with_ts.py`](../lidar/packets_parse/extract_lidar_pcd_with_ts.py) · [回到索引](#按传感器查找)

- **功能与场景**　定位帧内或帧间时间倒退、检查运动补偿输入。默认 `new_driver` 按通道偏移从包时间回推，保留 `per_packet`、`driver_original` 两种历史模型用于对照。
- **输入**　原始包 MCAP。`--start` 和 `--end` 须成对给出，按雷达源时间的 Unix 秒筛选包，包含两个端点。`--invalid-points` 可选 `nan`、`zero`、`drop`，默认 `nan`。
- **输出**　`output/timed/new_driver/frame_timestamps_new_driver.csv` 记录帧首尾时间、点数和部分帧标记。只有加 `--save-pcd` 才保存含 `timestamp` 的 PCD，逐点时间为 float64 秒。`--binary` 可改用二进制 PCD。帧首尾按原始点序计算，时间倒退时不能用最小值和最大值代替。

```bash
python3 tools.py run lidar-pcd data/lidar.mcap --mode new_driver --save-pcd --max-frames 3 --output-dir output/timed
```

### lidar-compare 比较不同时间戳模型

**本地电脑** · [`lidar/packets_parse/compare_timestamp_modes.py`](../lidar/packets_parse/compare_timestamp_modes.py) · [回到索引](#按传感器查找)

- **功能与场景**　核查更换时间算法后帧首尾偏移和倒退次数是否变化。先用 [`lidar-pcd`](#lidar-pcd-导出逐点时间和帧时间表) 导出 `new_driver` 的帧时间表，再生成另一种模式的 CSV。
- **输入**　第一份 CSV 为基准，后续一份或多份为候选。各次提取需使用同一录包、时间范围、标定及无效点策略。默认帧末容差 50 ms。
- **输出**　终端和 `output/timed/compare.json` 中列出首尾时间差、倒退次数与未匹配数。只接受点数相同、非部分帧、时间窗口内双向唯一的配对，仍需原始包确认扫描身份。

```bash
python3 tools.py run lidar-pcd data/lidar.mcap --mode per_packet --max-frames 3 --output-dir output/timed
python3 tools.py run lidar-compare output/timed/new_driver/frame_timestamps_new_driver.csv \
  output/timed/per_packet/frame_timestamps_per_packet.csv --output output/timed/compare.json
```

### pcd-time 从文件名检查帧间隔

**本地电脑** · [`lidar/packets_parse/timestamp_utils.py`](../lidar/packets_parse/timestamp_utils.py) · [回到索引](#按传感器查找)

- **功能与场景**　已有一批 PCD，想快速发现跳时或倒退。默认按数字帧号排序，避免时间排序掩盖倒退。
- **输入**　包含 `frame_帧号_秒.小数.pcd` 的目录，也兼容时间后带 `s` 的旧命名。至少两帧才能计算间隔。示例目录来自 [`lidar-pcd`](#lidar-pcd-导出逐点时间和帧时间表) 的 `--save-pcd` 输出。
- **输出**　终端列出前 50 帧、UTC 时间范围、间隔统计和估算频率。只读取文件名，不能检查帧内逐点时间。

```bash
python3 tools.py run pcd-time output/timed/new_driver --order frame
```

### pcd-quality 统计点云质量和帧率

**本地电脑** · [`lidar/packets_parse/analyze_pcd_quality.py`](../lidar/packets_parse/analyze_pcd_quality.py) · [回到索引](#按传感器查找)

- **功能与场景**　比较各帧点数、距离、高度、强度及帧间隔，筛查点数突变或不规则出帧。
- **输入**　含 XYZI 字段的 PCD 目录，示例沿用 [`lidar-pcd`](#lidar-pcd-导出逐点时间和帧时间表) 保存的点云。按 5 Hz 检查，有其他转速时按实际帧率调整 `--expected-hz`。
- **输出**　终端显示逐帧统计、整体分布、异常帧及可解析的文件名时间信息。间隔大于标称周期 1.5 倍或小于 0.5 倍时单独统计。

```bash
python3 tools.py run pcd-quality output/timed/new_driver --expected-hz 5
```

### pcd-view 预览指定帧并导出图片

**本地电脑** · [`lidar/packets_parse/visualize_pcd.py`](../lidar/packets_parse/visualize_pcd.py) · [回到索引](#按传感器查找)

- **功能与场景**　查看某帧空间形状、离群点和高度分布，或给排查报告导出截图。
- **输入**　`--pcd-dir` 指向按帧命名的 PCD 目录。示例目录来自 [`lidar-xyzi`](#lidar-xyzi-快速导出普通点云)。省略帧号时打开首个可用帧，要看第 2 帧可在 `pcd-view` 后加 `2`。
- **输出**　终端打印点数和坐标范围，示例生成按高度着色的 `output/first.png`。省略 `--output` 时尝试 Open3D 或 Matplotlib 交互窗口。

```bash
python3 tools.py run pcd-view --pcd-dir output/xyzi --output output/first.png
```

### pcd-convert 合并降采样和转换点云

**本地电脑** · [`lidar/packets_parse/point_cloud_tools.py`](../lidar/packets_parse/point_cloud_tools.py) · [回到索引](#按传感器查找)

- **功能与场景**　合并静态场景多帧，降低点密度后交给其他软件。直接合并不进行运动补偿和坐标配准。
- **输入**　`merge` 或 `merge_downsample` 读取帧目录，例如 [`lidar-xyzi`](#lidar-xyzi-快速导出普通点云) 的输出，`--voxel-size 0.05` 表示 5 cm 体素。`export` 读取单个 PCD，格式支持 `pcd_ascii`、`xyz`、`ply`、`las`。
- **输出**　示例依次生成 `output/merged.pcd` 和 `output/merged.las`。体素内保留首个点。转换只使用 XYZI，逐点时间、线号等扩展字段请保留在原文件里。

```bash
python3 tools.py run pcd-convert merge_downsample --pcd-dir output/xyzi --voxel-size 0.05 --output output/merged.pcd
python3 tools.py run pcd-convert export output/merged.pcd --format las --output output/merged.las
```

### lidar-foxglove 给录包追加预览点云

**本地电脑** · [`lidar/packets_parse/foxglove/mcap_add_lidar_points.py`](../lidar/packets_parse/foxglove/mcap_add_lidar_points.py) · [回到索引](#按传感器查找)

- **功能与场景**　在 Foxglove 里把雷达预览与其他传感器一起回放，适合只有原始包的录包。
- **输入**　源 MCAP 和一个尚不存在的目标文件，可用 `--calibration` 指定设备角度表。`--max-frames` 仅限制追加的预览帧。
- **输出**　`output/preview.mcap` 保留原记录并追加 `/sensor_tools/lidar_points_preview`。在 3D 面板订阅该通道。预览数据用于显示，部署点云和精确时序需另行核对。

```bash
python3 tools.py run lidar-foxglove data/lidar.mcap output/preview.mcap --max-frames 3
```

## UWB

先看数据来源。机器人在线状态用 `uwb-smoke`。BLE 台架产生的串口 CSV 用 `uwb-angle`、`uwb-angles` 或 `uwb-logs`。录包里的测距话题用 `uwb-csv` 或 `uwb-clean`。要评估误差，还需准备带真值的录包或供应商原始 CSV。

### uwb-smoke 检查固件连接和测距

**机器人在线或隔离台架** · [`uwb/smoke_test/uwb_smoke_test.py`](../uwb/smoke_test/uwb_smoke_test.py) · [回到索引](#按传感器查找)

- **功能与场景**　例行检查用 `online`，查看 Anchor、Tag 版本、连接、电量、测距帧率、字段完整性和当前故障。独立串口检查用 `standalone`，验证 Anchor 通信、重启恢复、心跳和 CRC。
- **输入**　在线依赖已部署的 Aorta 服务和 `uwb/ranging`。最低帧率默认 18 Hz，可用 `--min-frame-rate` 覆盖。在线命令不会主动开启测距。串口模式需指定实际端口并允许控制。
- **输出**　终端逐项结果和指定目录下的 `smoke_test_report_时间.json`。若采集前后均为 `CONNECTED` 且零帧，测距项跳过，整体检查不完整。前后均为 `RANGING` 却零帧，测距项失败。详见[冒烟判定规则](../uwb/smoke_test/README.md)。

**机器人在线检查**，在完整仓库根目录运行以下命令。

```bash
python3 tools.py run uwb-smoke --mode online --ranging-duration 10 --output-dir /tmp/uwb_reports
```

只复制 `uwb/smoke_test/` 时，在该目录改用下面的命令。

```bash
python3 uwb_smoke_test.py --mode online --ranging-duration 10 --output-dir /tmp/uwb_reports
```

**仅用于隔离台架**。下面这条命令会向串口发送指令并重启 Anchor。脚本不会自动停止或恢复生产服务，执行前确认目标设备和串口均已隔离。

```bash
python3 tools.py run uwb-smoke --mode standalone --serial-port /dev/ttyUSB0 \
  --allow-device-control --output-dir /tmp/uwb_bench_reports
```

### uwb-deploy 从电脑部署 BLE 台架工具

**本地电脑发起，写入远端** · [`uwb/ble_tools/deploy.py`](../uwb/ble_tools/deploy.py) · [回到索引](#按传感器查找)

- **功能与场景**　把 BLE 运行脚本和必要模块传到指定 Linux 主机，适合需要在新台架上准备环境时使用。已直接复制完整目录可跳过这步。
- **输入**　本地可用的 `ssh`、`scp` 和有效 SSH 目标。把 `my-bench` 换成已配置的别名或 `用户@主机`。远端需有 Python、pip、tar、dbus-python 和 PyGObject，并能安装 pyserial。
- **输出**　远端新建 `/tmp/uwb-bench-日期-时间/`，放入脚本、归档和 `deps/`。终端显示目标目录和 [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架) 的启动命令。使用 `--remote-dir` 可指定尚不存在的绝对路径。部署不会启动广播或测距。

```bash
python3 tools.py run uwb-deploy --host my-bench
```

### uwb-ble 启动手机与模组的 BLE 测距台架

**隔离的 Linux 台架或机器人** · [`uwb/ble_tools/run_uwb_ble.py`](../uwb/ble_tools/run_uwb_ble.py) · [回到索引](#按传感器查找)

- **功能与场景**　作为 BLE 外设与兼容的 iPhone Qorvo Nearby Interaction 应用建立会话，记录模组输出的测距数据。
- **输入**　BlueZ、dbus-python、PyGObject、pyserial、蓝牙适配器、手机应用和独占串口。默认串口 `/dev/ttyS7`，波特率 115200。示例改用 USB 串口，请按接线替换。
- **输出**　终端打印测距和帧率。示例写入 `logs/serial_a.csv` 和 `logs/serial_a.log`，下一轮请换新文件名。用 `Ctrl+C` 结束，`--no-csv` 可关闭记录。

**会启动广播并发送串口配置**。仅在确认串口已隔离后运行。使用完整仓库时在根目录运行以下命令。

```bash
python3 tools.py run uwb-ble --port /dev/ttyUSB0 --allow-device-control --csv-path logs/serial_a.csv
```

只复制 `uwb/ble_tools/` 时，在该目录改用下面的命令。

```bash
python3 run_uwb_ble.py --port /dev/ttyUSB0 --allow-device-control --csv-path logs/serial_a.csv
```

若用 `uwb-deploy` 部署，进入它打印的远端目录，改用下面一行加载该目录中的 pyserial。同样会启动广播并配置串口。

```bash
PYTHONPATH=.:deps bash start_uwb.sh --port /dev/ttyUSB0 --allow-device-control --csv-path logs/serial_a.csv
```

测完将两轮 CSV 分别复制到本地 `data/serial_a.csv` 和 `data/serial_b.csv`，供 [`uwb-angle`](#uwb-angle-分析一次测距的角度变化)、[`uwb-angles`](#uwb-angles-对比多轮角度稳定性) 和 [`uwb-logs`](#uwb-logs-对比串口距离和帧率) 使用。

### uwb-desai 监听德赛模组串口

**连接模组的隔离台架或机器人** · [`uwb/desai_ble/run_uwb_ble.py`](../uwb/desai_ble/run_uwb_ble.py) · [回到索引](#按传感器查找)

- **功能与场景**　被动查看已经在输出的德赛协议 `0xC5` 测距帧，检查 CRC、解析结果、距离、角度、俯仰角、置信度和 RSSI。不会发起手机 BLE 会话。
- **输入**　可独占读取的串口、波特率和监听时长。默认 `/dev/ttyS7`、115200、10 秒。即使只监听，也不能和正在使用串口的服务共用。
- **输出**　终端逐帧提示和结束汇总，包括帧数、错误次数、时长和 FPS。没有自动生成 CSV，需阅读终端统计确认是否收到数据。

注意 `uwb/desai_ble/run_uwb_ble.py` 与 [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架) 的脚本同名。使用完整仓库时请从根目录按工具名启动。

```bash
python3 tools.py run uwb-desai --port /dev/ttyUSB0 --baudrate 115200 --duration 10
```

只复制 `uwb/desai_ble/` 时，在该目录改用下面的命令。

```bash
python3 run_uwb_ble.py --port /dev/ttyUSB0 --baudrate 115200 --duration 10
```

### uwb-angle 分析一次测距的角度变化

**本地电脑** · [`uwb/ble_tools/analyze_angle_test6.py`](../uwb/ble_tools/analyze_angle_test6.py) · [回到索引](#按传感器查找)

- **功能与场景**　寻找转向、遮挡或姿态变化时的最大角度跳变，查看变化时刻和角速度。
- **输入**　一份 [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架) 生成的串口 CSV，至少包含 `elapsed_s`、`angle_deg`、`distance_m`。至少两帧，总时长为正，时间不得倒退。
- **输出**　`output/angle/6_angle_detailed_analysis.png` 和终端分段统计。角度变化按最短方向计算，例如 359° 到 1° 的变化为 +2°。

```bash
python3 tools.py run uwb-angle data/serial_a.csv --output-dir output/angle
```

### uwb-angles 对比多轮角度稳定性

**本地电脑** · [`uwb/ble_tools/analyze_angle_all.py`](../uwb/ble_tools/analyze_angle_all.py) · [回到索引](#按传感器查找)

- **功能与场景**　比较不同手机姿态或安装条件下的角度波动，查看跨零数据的圆均值、圆标准差和最小覆盖弧。
- **输入**　一份或多份 [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架) 生成的串口 CSV，至少含 `elapsed_s`、`angle_deg`。建议用不同文件名表示场景。
- **输出**　`output/angles/angle_stats_all.csv` 和三张角度、分布、角速度对比图。每帧绝对变化按小于 1°、1° 至不足 5°、至少 5° 分组。

```bash
python3 tools.py run uwb-angles data/serial_a.csv data/serial_b.csv --output-dir output/angles
```

### uwb-logs 对比串口距离和帧率

**本地电脑** · [`uwb/ble_tools/analyze_uwb_logs.py`](../uwb/ble_tools/analyze_uwb_logs.py) · [回到索引](#按传感器查找)

- **功能与场景**　比较多轮测距的距离波动、帧率变化和长间隔，定位某一轮测距不稳定的时间段。
- **输入**　一份或多份 [`uwb-ble`](#uwb-ble-启动手机与模组的-ble-测距台架) 生成的台架 CSV，包含 `elapsed_s`、`angle_deg`、`distance_m`、`pitch_deg`、`fps`、`frame_gap_ms`。
- **输出**　`output/serial/summary_stats.csv` 和五张图。汇总表统计大于 200 ms 的间隔，趋势图按 3 秒滑窗内的实际时间计算帧率。长间隔原因需另查，见[帧率口径](../uwb/ble_tools/README_FPS_LOGGING.md)。

```bash
python3 tools.py run uwb-logs data/serial_a.csv data/serial_b.csv --output-dir output/serial
```

### uwb-csv 全量导出测距记录

**本地电脑** · [`uwb/truth_value_analysis/mcap_to_csv_cdr_correct.py`](../uwb/truth_value_analysis/mcap_to_csv_cdr_correct.py) · [回到索引](#按传感器查找)

- **功能与场景**　需要保留全部可解码测距帧、另做统计或排查低置信度记录时使用。此入口不按距离或置信度过滤。
- **输入**　含 `/uwb/data` 或 `uwb/ranging` 的 MCAP。可用 `--topic` 指定完整通道。消息需包含距离、角度、俯仰角及滤波后的距离和角度。
- **输出**　`output/uwb/sample_corrected.csv`，含时间、测距、置信度、原始与滤波 XY 等字段。角度归一化到 [0°, 360°)。`timestamp_ns` 优先取消息源时间，另保留 `publish_time_ns` 和 `log_time_ns`。

```bash
python3 tools.py run uwb-csv data/uwb.mcap -o output/uwb/sample_corrected.csv
```

### uwb-clean 按条件筛选测距并汇总信号

**本地电脑** · [`uwb/mcap_tools/vis_ansys/mcap_to_csv.py`](../uwb/mcap_tools/vis_ansys/mcap_to_csv.py) · [回到索引](#按传感器查找)

- **功能与场景**　过滤无效距离、低置信度帧，或为轨迹动画准备数据。默认逐行写出，适合大录包。
- **输入**　测距 MCAP，可选 INI。默认距离范围 0 至 50 m，置信度阈值为 0 时不按置信度筛选。正阈值会排除置信度缺失和低于阈值的帧。命令行 `--topic` 优先于配置。
- **输出**　`output/uwb/clean.csv`，含筛选后的测距、两组 XY、估算高度 `z_m_est` 和 RSSI 统计。没有有效帧时会报错，并保留原有输出文件。

示例将下面内容保存为 `data/clean.ini`。这里用 80 演示筛选规则，实际阈值按测试目的设置。直接用默认值时可去掉命令中的 `-c data/clean.ini`。

```ini
[parse]
topic = /uwb/data

[clean]
min_distance_m = 0
max_distance_m = 50
pos_confidence_min = 80
drop_zero_distance = true
angle_normalize = true
```

```bash
python3 tools.py run uwb-clean data/uwb.mcap -c data/clean.ini -o output/uwb/clean.csv
```

### uwb-derive 给录包追加距离和角度加速度

**本地电脑** · [`uwb/rosbag_tools/uwb.py`](../uwb/rosbag_tools/uwb.py) · [回到索引](#按传感器查找)

- **功能与场景**　在 Foxglove 中把距离、方向突变与其他传感器事件放到同一时间轴上观察。
- **输入**　测距 MCAP 和一个尚不存在的输出文件。至少需要三条时间递增的有效测距样本。优先使用消息源时间，缺失时用发布时间。
- **输出**　`output/uwb/derived.mcap` 保留原记录，并在 `/uwb/derived/` 下增加 `dist_accel`、`angle_accel_raw`、`angle_accel_filtered`。距离使用滤波值，单位为输入距离单位每平方秒，角加速度为 °/s²。差分会放大噪声，不能直接当作 IMU 测量。

```bash
python3 tools.py run uwb-derive data/uwb.mcap output/uwb/derived.mcap
```

### uwb-plot 绘制二维或三维轨迹

**本地电脑** · [`uwb/visualization/plot_uwb_csv.py`](../uwb/visualization/plot_uwb_csv.py) · [回到索引](#按传感器查找)

- **功能与场景**　快速检查轨迹偏移、离群点和活动范围。只需一张静态图时用这个入口。
- **输入**　含完整 XY 列的 CSV，可以使用 [`uwb-csv`](#uwb-csv-全量导出测距记录) 或 [`uwb-clean`](#uwb-clean-按条件筛选测距并汇总信号) 的结果。用 `--x-col` 和 `--y-col` 成对指定坐标。三维模式还需要 `pitch`（度）和相应距离（米）。
- **输出**　示例生成原始 XY 散点图和带估算高度的三维图。省略 `-o` 会打开窗口。高度按距离乘俯仰角正弦估算。

```bash
python3 tools.py run uwb-plot output/uwb/clean.csv --mode 2d --x-col raw_x_m --y-col raw_y_m -o output/uwb/xy.png
python3 tools.py run uwb-plot output/uwb/clean.csv --mode 3d -o output/uwb/xyz.png
```

### uwb-animation 对照原始与滤波轨迹动画

**本地电脑** · [`uwb/mcap_tools/vis_ansys/visualization.py`](../uwb/mcap_tools/vis_ansys/visualization.py) · [回到索引](#按传感器查找)

- **功能与场景**　观察转弯、跳点或遮挡恢复前后，两条轨迹的差异。每行生成一帧，长记录建议先选短片段。
- **输入**　含 `raw_x_m`、`raw_y_m`、`filtered_x_m`、`filtered_y_m` 四列有限数值的 CSV，示例文件来自 [`uwb-clean`](#uwb-clean-按条件筛选测距并汇总信号)。`--fps` 控制播放速度，不能还原不等间隔的采样时间。
- **输出**　`output/trajectory/trajectory_raw_vs_filtered.png` 和 `trajectory_anim.gif`。默认保存两种文件，加 `--animate` 会另外显示交互窗口。

```bash
python3 tools.py run uwb-animation output/uwb/clean.csv -o output/trajectory --fps 20 --px-width 480 --px-height 480
```

### uwb-report 按历史版本标签对比测距

**本地电脑** · [`uwb/mcap_tools/uwb_data_b1_b2_compare/uwb_analysis_visualization_latest.py`](../uwb/mcap_tools/uwb_data_b1_b2_compare/uwb_analysis_visualization_latest.py) · [回到索引](#按传感器查找)

- **功能与场景**　对比多批测距的距离分布、角度圆统计和滤波轨迹。没有外部真值时可先观察分布变化。
- **输入**　一份由 [`uwb-csv`](#uwb-csv-全量导出测距记录) 导出的完整测距 CSV，或递归查找 `*_corrected.csv` 的目录。路径里明确的 `007`、`062` 等历史标签用于分组，无法唯一识别时归到 `unknown`。标签不能证明实际固件版本。
- **输出**　`output/versions/uwb_analysis_report_latest.md` 和 `charts/` 下的分组图表。同时有 007 与 062 数据才生成跨版本对比图，`--animate` 可另存轨迹 GIF。

```bash
python3 tools.py run uwb-report output/uwb/sample_corrected.csv --output-dir output/versions
```

### uwb-batch 批量计算距离角度和高度偏差

**本地电脑** · [`uwb/mcap_tools/uwb_data_b1_b2_compare/batch_mcap_analysis.py`](../uwb/mcap_tools/uwb_data_b1_b2_compare/batch_mcap_analysis.py) · [回到索引](#按传感器查找)

- **功能与场景**　快速汇总一批已知摆放位置的测距数据，查看每一帧的测量值减真值以及整体误差分布。
- **输入**　`data/bench/` 第一层的 MCAP，按 `距离_角度_高度_序号.mcap` 命名。例如 `100_30_25_0.mcap` 表示 100 cm、30°、25 cm、序号 0。测量值优先使用滤波值，角度取最短有符号差，高度由测距与俯仰角估算。
- **输出**　`output/batch/` 中的 `uwb_all_data_with_diffs.csv`、`uwb_diff_stats_summary.csv`、`uwb_analysis_report.md` 和 `charts/`。距离、高度偏差用厘米，角度偏差用度。

```bash
python3 tools.py run uwb-batch data/bench --output-dir output/batch
```

### uwb-truth 按高度筛选并生成逐文件真值报告

**本地电脑** · [`uwb/truth_value_analysis/uwb_analysis_pipeline.py`](../uwb/truth_value_analysis/uwb_analysis_pipeline.py) · [回到索引](#按传感器查找)

- **功能与场景**　需要按高度拆分测试、追溯单个录包、统计异常比例或交付整体报告时使用。重点评估距离和角度，高度作为筛选条件。
- **输入**　录包按 [`uwb-batch`](#uwb-batch-批量计算距离角度和高度偏差) 的 `距离_角度_高度_序号.mcap` 命名。`-s` 可重复指定目录。`--filter-height 0` 只选高度为 0 cm 的样本，删除此选项可分析全部高度。`--distance-unit` 指测量数据的单位，默认米，文件名距离仍按厘米解析。
- **输出**　`output/truth/raw_data/` 保存录包副本，`processed_results/` 下有 `per_file_stats/`、`accuracy_reports/`、`overall/overall_summary.pdf` 及汇总 CSV。输出目录应独立于输入目录，并预留副本空间。

```bash
python3 tools.py run uwb-truth -s data/bench --recursive --filter-height 0 --output-dir output/truth
```

> `--clean` 会删除输出目录中已有的 `raw_data/`，常规分析可省略。真值接近零时相对误差会很大，建议同时查看米和度表示的绝对差。详见[真值报告说明](../uwb/truth_value_analysis/README.md)。

### uwb-vendors 比较飞睿和全迹数据

**本地电脑** · [`uwb/vendor_compare/main_analysis.py`](../uwb/vendor_compare/main_analysis.py) · [回到索引](#按传感器查找)

- **功能与场景**　复用历史台架方案，对照静态、遮挡、动态场景表现。运行前先确认两家数据覆盖相同场景。
- **输入**　`data/vendors/` 下的 `feirui_test/` 和 `quanji_test/`，静态和遮挡场景按完整文件名匹配，具体名称见[场景加载代码](../uwb/vendor_compare/uwb_data_analyzer.py)。飞睿常用列有 `timestamp`、`distance_cm`、`azimuth_deg`，全迹常用列有 `时间`、`原始角度`、`车中心距离`。该流程固定给全迹方位角加 60°，需先核实安装方式。
- **输出**　`output/vendors/analysis_results.json`、`analysis_report.txt` 和对比图。终端会显示实际加载的测试名称和行数。单组动态轨迹图另写在输入目录的上一级，本例为 `data/analysis_results/dynamic_trajectory_场景名.png`。即使加了 `--no-plots`，动态分析仍会写这组图。

```bash
python3 tools.py run uwb-vendors --data-dir data/vendors --output-dir output/vendors
```

### uwb-static 复核全迹静态记录

**本地电脑** · [`uwb/vendor_compare/verify_quanji_1_2m_static.py`](../uwb/vendor_compare/verify_quanji_1_2m_static.py) · [回到索引](#按传感器查找)

- **功能与场景**　单独检查全迹 1.2 m 静态场景的原始角度、距离和时间列，排查与供应商对比报告的差异。这里查看未叠加安装偏移的原始角度。
- **输入**　全迹原始 CSV，保留 `原始角度`、`车中心距离` 等列。可用 `--original-json` 指向 [`uwb-vendors`](#uwb-vendors-比较飞睿和全迹数据) 的 JSON 结果做对照。没有对比报告时省略该选项及其路径。
- **输出**　`output/recheck/quanji_1_2m_static_recheck.json` 和 `output/recheck/plots/` 下的分布图、可用时间序列图。

```bash
python3 tools.py run uwb-static data/quanji_1_2m.csv --original-json output/vendors/analysis_results.json \
  --output-dir output/recheck
```

## 相关资料

- [独立复制目录与系统依赖](INDEPENDENT_TOOLS.md)列出可直接复制的文件夹和兼容脚本。
- [IMU 寄存器工具](../imu/imu_reg_tools/README.md)单独编译运行，不计入上面 43 个 Python 入口。
- [雷达时间模式与窗口](../lidar/packets_parse/README_TIMESTAMP_RANGE.md)说明源时间筛选与匹配限制。
- [迁移验证记录](AORTA_MIGRATION_STATUS.md)和[逐工具验证表](TOOL_VALIDATION_MATRIX.md)记录历史验证范围。当前部署版本和实机状态需要现场确认。

旧 ROS 台架 `uwb/bench_control` 保持独立。设备配置、录包、现场日志和生成的报告留在受控的数据目录，避免提交到公开仓库。

[回到索引](#按传感器查找)
