# 修改配置、重启后行走对比

此方案需要首次安装一次支持启动配置的 IMU 驱动。安装完成后，每组实验只改配置并重启
`locomotion.service`，不需要重新编译，不需要在线调参 socket。
不要在行走中重启运控；测试前让狗子趴下、保持静止。

## 文件与编译

单独复制整个 `imu_reg_tools` 文件夹即可。在 S100 上编译配置校验器：

```bash
g++ -std=c++17 -O2 -Wall -Wextra imu_config_check.cpp -o imu_config_check
```

校验器只读取文件，不访问 IMU，不操作服务。
提供的 `imu_startup.conf` 为默认基线：104 Hz、±4g、±250dps，各可选滤波器关闭。

## 首次设置

以下步骤适用于已经安装匹配驱动的 S100，安装状态以交付记录为准。
旧驱动即使设置环境变量也不会读取本文件。

```bash
mkdir -p /app_param/imu
# 仅在该目标文件尚不存在时首次复制，避免覆盖已有实验配置
cp -n imu_startup.conf /app_param/imu/imu_startup.conf
./imu_config_check /app_param/imu/imu_startup.conf
systemctl edit locomotion.service
```

在 override 中加入，保留已有其他配置：

```ini
[Service]
Environment="VITA_IMU_CONFIG_FILE=/app_param/imu/imu_startup.conf"
```

```bash
systemctl daemon-reload
# 狗子已趴下、静止后执行
systemctl restart locomotion.service
systemctl is-active locomotion.service
/usr/hobot/bin/logcat -d -s locomotion | tail -100
```

应看到 `IMU startup config source` 与 `IMU startup configuration verified`，
以及 ODR、量程、寄存器值、`driver-sample-hz` 和 `vqf-step-s`。
查看实际配置回读日志与最新数据，不能只凭服务为 active 判定测试通过。

## 每轮只改一项

```bash
cp /app_param/imu/imu_startup.conf /app_param/imu/before_test.conf
vi /app_param/imu/imu_startup.conf
./imu_config_check /app_param/imu/imu_startup.conf && systemctl restart locomotion.service
```

第一次备份后不要用后续实验配置覆盖唯一的基线备份。配置示例：

```ini
# 改为 208 Hz，其余参数不变
accel-odr=208
gyro-odr=208
accel-range=4
gyro-range=250
accel-lpf=off
accel-lpf-div=4
gyro-lpf=off
gyro-lpf-ftype=0
gyro-hpf=off
gyro-hpf-hz=0.016
```

| 配置项 | 支持值 |
| --- | --- |
| accel-odr / gyro-odr | 52、104、208、416、833 Hz，分别设置 |
| accel-range | 2、4、8、16，单位 ±g |
| gyro-range | 125、250、500、1000、2000、4000，单位 ±dps |
| accel-lpf | on / off，LPF2 开关 |
| accel-lpf-div | 4、10、20、45、100、200、400、800，截止频率为 ODR/该值 |
| gyro-lpf | on / off，LPF1 开关 |
| gyro-lpf-ftype | 0～7，实际带宽随陀螺仪 ODR 变化 |
| gyro-hpf | on / off |
| gyro-hpf-hz | 0.016、0.065、0.260、1.040 Hz |

允许空白、注释 `#` 和部分配置；未写的项采用生产默认值。
未知项、重复项、非法值、缺失文件或空配置文件会使初始化失败，不能带病继续行走。
建议保留样例的全部十项，使实验条件明确。

驱动启动时先解析、校验配置，再复位芯片并写入指定参数，逐寄存器回读；
量程换算系数同步更新，VQF 使用与采集线程相同的周期。
任一芯片 ODR 为 52 Hz 时，驱动/VQF 使用 50 Hz，其余支持档位使用 100 Hz。
现有对外发布线程可能仍以原频率发布最近样本，topic 帧率不等于芯片 ODR 或独立样本率。

重启后等待静态数据正常、滤波稳定，再由操作者执行同路线/同速度对比。
HPF 0.016 Hz 的参考稳定时间约 45 秒；寄存器回读成功不意味着滤波已经稳定。
软件与静态验证不能代替真实行走效果验证。

## 恢复基线

狗子趴下静止后执行：

```bash
cp /app_param/imu/before_test.conf /app_param/imu/imu_startup.conf
./imu_config_check /app_param/imu/imu_startup.conf && systemctl restart locomotion.service
```

恢复的是保存文件中的参数。若要恢复程序内置默认值，可移除本次添加的
`VITA_IMU_CONFIG_FILE` 环境变量，daemon-reload 并重启；保留其他 service override。
配置文件会跨服务重启保留，每次都重新读取；直接使用 `imu_diag` 写入的寄存器值则不属于持久配置。

## 驱动源码与验证状态

master 实现工作树：`vita-robot-imu-startup`，基线 `d58507ce79`。
199 构建使用发布版 `85ef4703b` 的完整原始文件树，只适配 IMU 相关改动，避免跨版本替换其他逻辑。
编译在 `kaifa` 的 `ubuntu-dev-yilun` 容器中进行，不使用 Mac Docker。
本文件记录用法；最终构建、部署和实测结果以本次交付记录为准。

## 199 实机验收（2026-09-20）

完整 ARM64 编译在 kaifa 通过；199 已完成 13 组寄存器回读与静态数据验收，
每组 200 帧，覆盖独立 ODR、量程、LPF2、LPF1、HPF 以及高 ODR/大量程组合。
原程序回滚与新程序重新安装也各检查 200 帧，结束时恢复 104 Hz、±4g、±250dps、滤波关闭。
仅完成静态基本检查，没有执行行走命令或验收行走稳定性。

[完整换机部署文档与二进制/工具附件](https://vitadynamics.feishu.cn/docx/CcYGd4UhSoAgORxbHdxcy0i4nue)。
附件仅适用于同硬件及匹配 `85ef4703b` 发布版/原程序哈希的新狗子，其他版本需要重新适配构建。
199 原程序备份：`/app_param/imu/backups/20260920-1745/locomotion_exec`。
