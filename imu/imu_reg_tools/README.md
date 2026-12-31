# IMU 参数工具

直接读芯片配置：`imu_read`（默认 `/dev/spidev0.0`）。它读取 WHO_AM_I 和 CTRL1～CTRL8，显示原始值及 ODR/量程/滤波解码；不读取配置文件、不写寄存器、不改共享 SPI 模式。要求设备已初始化为 SPI mode 3；两次读数不一致时报错，请在参数稳定后重试。它不是跨进程原子快照。

```bash
# Linux S100 原生编译；也可在开发机使用 aarch64-linux-gnu-g++
g++ -std=c++17 -O2 -Wall -Wextra imu_read.cpp -o imu_read
./imu_read
```

199 已安装快捷命令 `imu-read`；实机读取前后运控 PID 不变。其他狗需复制该二进制或编译源码后使用。

**按配置重启后做行走对比：**见 [启动配置指南](STARTUP_CONFIG_GUIDE.md)。这是当前选定方案；
下文的 socket 在线调参方案保留为此前实验实现，不是启动配置方案的依赖。

换到另一只狗时，按 [换机编译与使用指南](DEPLOYMENT_GUIDE.md) 操作。

整个 `imu_reg_tools` 文件夹可单独复制，不需要安装 MySensorTools 或 Python 包。

- **`imu_reg_tool`：在线调参**，由运行中的 IMU 驱动执行写入、回读和数据换算同步。
- **`imu_diag`：离线诊断、量程和 ODR 修改**，直接操作 SPI，无需更新驱动；不能与机器人驱动同时运行。

## 在线调参的前提

机器人必须先部署带运行时调参接口的 `vita-robot` 驱动，并在启动持有 IMU 的服务时设置
`VITA_IMU_TUNING_SOCKET=/run/vita-imu-tuning.sock`。当前 S100 的持有者是
`locomotion.service`。旧驱动没有该接口，单独复制工具不能让旧驱动获得此能力。
首次部署需要一次驱动更新/服务重启；部署完成后，下列调参命令不重启服务。

**当前验证状态（2026-09-20）：**已在 199 S100 编译工具、运行模拟寄存器测试，以及
实际驱动/VQF 的模拟 SPI 集成测试。下文 socket 方案尚未完成真实芯片在线写入或行走对比。
199 后续已部署并静态验收的是顶部链接中的“启动配置”驱动，不提供本节的在线 socket 接口。
驱动适配基于 `vita-robot` master `d58507ce79`，位于独立分支
`feat/imu-runtime-tuning-20260920`。接口头文件随本文件夹提供；不能仅把头文件放进旧驱动即视为安装完成。

## 编译与逐项设置

在 **S100** 中执行（不是 X5）：

```bash
g++ -std=c++17 -O2 -Wall -Wextra imu_reg_tool.cpp -o imu_reg_tool
./imu_reg_tool show
./imu_reg_tool save before_test.conf

# 每次选择一项修改，然后查看回读结果、静止观察，再由操作者行走对比。
./imu_reg_tool set accel-odr 208
./imu_reg_tool set gyro-odr 208
# 或一次设置两者：
./imu_reg_tool odr both 208

./imu_reg_tool set accel-range 8
./imu_reg_tool set gyro-range 1000
./imu_reg_tool set accel-lpf-div 10
./imu_reg_tool set accel-lpf on
./imu_reg_tool set gyro-lpf-ftype 6
./imu_reg_tool set gyro-lpf on
./imu_reg_tool set gyro-hpf-hz 0.016
./imu_reg_tool set gyro-hpf on

./imu_reg_tool show
./imu_reg_tool restore before_test.conf
```

这些命令是分别使用的示例，不是建议一次执行的配置组合。接口只允许与服务相同的用户访问
（199 为 root）。如使用自定义路径，在命令前加 `--socket /绝对路径/imu.sock`。

| 参数 | 可选值 | 含义 |
| --- | --- | --- |
| `accel-odr` / `gyro-odr` | 52、104、208、416、833 | 芯片 ODR，Hz；独立设置 |
| `accel-range` | 2、4、8、16 | ±g |
| `gyro-range` | 125、250、500、1000、2000、4000 | ±dps |
| `accel-lpf` | on / off | 加速度 LPF2 开关 |
| `accel-lpf-div` | 4、10、20、45、100、200、400、800 | LPF2 截止频率 = 加速度 ODR / 该值 |
| `gyro-lpf` | on / off | 陀螺仪 LPF1 开关 |
| `gyro-lpf-ftype` | 0～7 | LPF1 带宽编码，实际 Hz 随陀螺仪 ODR 变化 |
| `gyro-hpf` | on / off | 陀螺仪 HPF 开关 |
| `gyro-hpf-hz` | 0.016、0.065、0.260、1.040 | HPF 截止频率，Hz |

`show` 输出当前设置、原始寄存器、滤波带宽以及驱动/VQF 周期。芯片 ODR 与软件采样频率
不同：任一 ODR 为 52 Hz 时，驱动/VQF 使用 50 Hz；其余选项保持 100 Hz。
这意味着 **52 Hz 测试同时改变了软件采样周期**，不能把差异只归因于芯片 ODR。
LPF 关闭时保留其带宽编码，便于重新开启。

寄存器定义及 LPF 带宽依据 [ST ASM330LHH 数据手册 Rev 4](https://www.st.com/resource/en/datasheet/asm330lhh.pdf)
表 38～58。历史测试文档中部分 LPF1 数值与该版本不同；工具按数据手册显示。
HPF 0.016 Hz 的参考稳定时间约 45 秒；修改后需等待滤波稳定并确认静态输出，再开始对比。
寄存器回读成功不表示滤波器已经稳定，也不代表该参数适合行走控制。

## 修改与恢复行为

- 驱动在完整样本之间处理修改，保留无关寄存器位，写后回读。
- 量程变更同步换算系数；50/100 Hz 切换保留 VQF 姿态和已估计零偏，并重建依赖周期的滤波状态。
- 写入或校验失败会恢复原设置；即使回滚成功，也会丢弃可能属于中间配置的旧样本。
- 回复成功前完成换算/周期同步和旧样本清理。滤波稳定和真实数据质量仍需观察。
- 如果回滚或同步失败，驱动停止采集并报告错误，避免继续发布单位不确定的数据。
- `save` 保存上述十项参数，不覆盖已有文件；`restore` 恢复这些参数，不复位芯片。
  修改是易失的，服务重启会恢复驱动默认值，不自动加载保存文件。
- 旧驱动无接口或连接失败时直接报错，绝不退回直接写 SPI。通信超时意味着结果未知，先 `show` 核对。
- 工具不启动/停止机器人服务，也不发送行走命令。

## 无硬件回归测试

```bash
python3 tests/test_cli.py
```

测试会复制所需文件到临时目录编译，验证所有 ODR/量程/滤波选项、无效输入、写入失败、
回读不一致、回滚、配置保存/恢复和 socket 生命周期。需要 C++17 编译器与 Python 3 标准库。
`tests/test_vqf.cpp` 是驱动侧的额外集成测试，需要该驱动使用的 VQF 源码；不是工具使用依赖。

---

# 离线诊断：imu_diag

ASM330LHHTR IMU 全链路诊断工具，用于快速定位 IMU 数据异常（全 0 / 偶发丢失）的根因。

> 源码同步备份自：`vita-robot/src/middleware/sensor/imu/test/imu_diag.cpp`
> 放在此处是为了防止 vita-robot 代码更新覆盖丢失。

---

## 编译

在机器人（S100/X5，aarch64 Linux）上直接编译，**无任何外部依赖**：

```bash
g++ -std=c++17 -O2 imu_diag.cpp -o imu_diag
```

---

## 用法

```
./imu_diag [spi_dev] [sample_type] [hz]        全链路诊断 + 实时监控
./imu_diag <spi_dev> range show                查看当前量程
./imu_diag <spi_dev> range accel <range_g>     修改加速度计量程
./imu_diag <spi_dev> range gyro <range_dps>    修改陀螺仪量程
./imu_diag <spi_dev> odr show                  查看当前芯片 ODR
./imu_diag <spi_dev> odr accel <Hz>            修改加速度 ODR
./imu_diag <spi_dev> odr gyro <Hz>             修改陀螺仪 ODR
./imu_diag <spi_dev> odr both <Hz>             同时修改两者 ODR
./imu_diag <spi_dev> restore                   恢复机器人默认配置
```

> **运行前必须停止持有该 SPI 的服务；当前 S100 是 `locomotion.service`。**
> 这是离线工具，监控也会读取传感器输出寄存器。 工具修改的是芯片易失寄存器，IMU 驱动重启后会重新写入
> 生产默认配置。

| 平台 | SPI 设备 | sample_type |
|------|----------|-------------|
| S100 | `/dev/spidev0.0` | `bsample` |
| X5   | `/dev/spidev2.0` | `bsample` |

### 旧驱动下修改 ODR（不需要更新驱动）

停止实际持有 SPI 的服务后，在 S100 中执行：

```bash
./imu_diag /dev/spidev0.0 odr show
./imu_diag /dev/spidev0.0 odr accel 208
./imu_diag /dev/spidev0.0 odr gyro 208
# 或同时修改两者
./imu_diag /dev/spidev0.0 odr both 208
./imu_diag /dev/spidev0.0 odr show
./imu_diag /dev/spidev0.0 bsample 20
```

可设置 52、104、208、416、833 Hz。命令保留量程和滤波位，写后回读整个控制寄存器。
写入或回读失败时尝试恢复修改前的寄存器；恢复失败会明确报告 `ROLLBACK FAILED`。
监控中的 `20` 是工具读取频率，不是芯片 ODR；`odr show` 是配置回读，不是实际采样率测量。
退出监控后可以用 `restore` 恢复默认 104 Hz、±4g、±250dps，再启动原服务。
原驱动重启会重写默认配置，所以这个流程用于独立芯片实验，不能保持修改后配置直接启动旧驱动行走。

Linux 上的无硬件 ODR 回归测试：

```bash
g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
  tests/test_diag_odr.cpp -Wl,--wrap=ioctl -o /tmp/test_diag_odr
/tmp/test_diag_odr
```

该测试使用模拟 SPI，覆盖所有 ODR/目标选择、量程与滤波位保留、读写异常、回读不一致、回滚和命令行参数。

### 常用示例

```bash
# 全链路诊断 + 实时监控（最常用）
./imu_diag /dev/spidev0.0 bsample

# 指定监控频率 50Hz
./imu_diag /dev/spidev0.0 bsample 50

# 查看当前量程及寄存器值
./imu_diag /dev/spidev0.0 range show

# 加速度计支持 ±2g、±4g、±8g、±16g
./imu_diag /dev/spidev0.0 range accel 8

# 陀螺仪支持 ±125/250/500/1000/2000/4000 dps
./imu_diag /dev/spidev0.0 range gyro 1000

# 软件复位后恢复机器人生产默认值：
# Accel 104Hz ±4g，Gyro 104Hz ±250dps，BDU=1，IF_INC=1
./imu_diag /dev/spidev0.0 restore
```

量程命令采用 read-modify-write，只修改量程位，保留当前 ODR 和滤波配置；
写入后会强制回读校验。诊断和监控模式会根据当前量程自动选择正确的
mg/LSB、mdps/LSB 换算系数。

---

## 诊断输出说明

工具按如下 6 层逐层排查，自动定位根因：

| 层级 | 检查内容 | 能排除什么 |
|------|----------|------------|
| **Layer 1** | `WHO_AM_I` 是否 = `0x6B` | SPI 线路 / CS 极性 / 供电 |
| **Layer 2** | `CTRL1~CTRL3` 寄存器值 | `Init()` 未执行 / SPI Write 失败 |
| **Layer 3** | `STATUS_REG` `XLDA`/`GDA` bit | ODR=0 Power-Down / BDU 锁定 |
| **Layer 4** | 输出寄存器原始 hex + int16 | **寄存器本身是否就是 0** |
| **Layer 5** | 换算后物理量 + accel norm | scale 系数是否正确 |
| **Layer 6** | 坐标变换后结果 | bsample/asample 变换是否异常 |
| **Monitor** | 实时滚动输出，全 0 行红色高亮 | 偶发 vs 持续问题 |

---

## 常见故障与根因

### 故障 1：WHO_AM_I 读回 `0x00`
- MISO 被拉低，可能原因：芯片供电异常 / 芯片损坏 / MISO 短路到 GND

### 故障 2：WHO_AM_I 读回 `0xFF`
- MISO 悬空，SPI 线未接 / CS 极性错误

### 故障 3：WHO_AM_I 正常，但 `restore` 写后回读不一致
- **MOSI（SDI）线路故障**（虚焊 / 断路）
- 读走 MISO，写走 MOSI，两者独立
- 虚焊时 WHO_AM_I 偶尔能读到（1 字节概率性成功），写操作需 2 字节全部到达故障率更高
- **修复：补焊 IMU 的 MOSI/SDI 引脚**

### 故障 4：WHO_AM_I 正常，CTRL 正常，数据全 0
- BDU=1 时数据寄存器被锁定，尝试重新读取
- ODR 太低，等待 DATA READY bit 置位

### 故障 5：寄存器有数据，但上层数据异常
- 核对实际运行驱动、换算系数以及 Aorta 发布/订阅链路；旧 ROS 命令不适用于当前 master。

---

## 关键寄存器速查

| 寄存器 | 地址 | 正常值 | 说明 |
|--------|------|--------|------|
| WHO_AM_I | 0x0F | 0x6B | 芯片 ID，只读 |
| CTRL1_XL | 0x10 | 0x48 | Accel 104Hz ±4g |
| CTRL2_G  | 0x11 | 0x40 | Gyro  104Hz ±250dps |
| CTRL3_C  | 0x12 | 0x44 | BDU=1, IF_INC=1 |
| STATUS_REG | 0x1E | 0x03 | bit0=XLDA, bit1=GDA |
| OUTX_L_G | 0x22 | — | Gyro X 低字节 |
| OUTX_L_XL | 0x28 | — | Accel X 低字节 |

工具根据 CTRL1_XL/CTRL2_G 当前量程动态选择换算系数：

- Accel ±2/4/8/16g：0.061/0.122/0.244/0.488 mg/LSB
- Gyro ±125/250/500/1000/2000/4000dps：
  4.37/8.75/17.5/35/70/140 mdps/LSB
- Temp：`raw / 256 + 25` → 单位 °C

未安装在线调参适配的驱动固定按 ±4g、±250dps 换算；驱动启动时恢复默认值。
因此 `imu_diag` 的量程修改只用于停止驱动后的独立诊断和实验。

## Linux 离线回归

在本目录使用支持 C++17 的编译器、Linux SPI 头文件和 Python 3 运行以下检查。

```bash
bash tests/run_linux.sh
```

脚本在临时目录编译四个工具，检查启动配置、模拟 SPI 读写与回滚、模拟驱动套接字和配置保存恢复。默认跳过外部 VQF 集成。若已有配套源码，可将 `VQF_ROOT` 指向包含 `vqf/vqf/cpp/vqf.cpp` 的目录再运行。测试不访问真实 SPI 设备，实机读写和行走效果需另行验证。
