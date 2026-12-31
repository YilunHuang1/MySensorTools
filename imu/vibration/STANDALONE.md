# 单文件夹使用

复制本文件夹即可使用；如含 `sensor_tools` 子目录，也要一起复制。
在本文件夹内执行：

```bash
python3 -m pip install -r requirements.txt
python3 analyze_vibration.py --help
```

不需要安装 MySensorTools 项目，不需要复制仓库根目录或生成部署包。
Python 版本要求 3.10+。输入数据路径由命令参数指定；数据不会随工具复制。

## 用自己的采集窗口比较振动

创建 `windows.json`。`path` 可以是 MCAP 或 ROS bag 目录，相对路径按配置文件所在目录解析。`starts` 填各段开始时的录制时间，单位为 Unix 秒。以下数字仅演示格式。

```json
{
  "baseline": {"path": "before.mcap", "starts": [1700000000.2, 1700000010.5]},
  "with_pad": {"path": "after.mcap", "starts": [1700000060.0, 1700000070.0]}
}
```

```bash
python3 analyze_vibration.py --config windows.json --duration 1.5 \
  --topic imu_raw --gyro-unit dps --accel-unit g --output-dir output/vibration
```

先核实传感器单位，`--gyro-unit` 和 `--accel-unit` 只标记单位，不换算数据。对比优先选 `1_No_Pad`，否则按 JSON 中第一组作为基准。窗口重叠的样本会在各自窗口参与统计。

每段至少需要四个有限样本，时间戳不能重复。频谱使用段内平均采样间隔、去均值和 Hann 窗，按单边幅度归一化，再在公共频率范围内插值并等权平均。图上人为添加的段间间隔不参与计算。若实际采样有较大抖动或缺口，应先核查时序再解释频谱。输出包括统计 CSV、时域图、频谱图和统计柱状图。
