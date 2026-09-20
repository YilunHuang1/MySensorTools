# IMU 工具换机编译与使用指南

**当前选定的是“改配置、重启服务”方案，直接阅读 [启动配置指南](STARTUP_CONFIG_GUIDE.md)。**
本文的 socket 在线调参章节属于此前方案；两种驱动接口不能混用。

适用：装有 ASM330LHH、由 S100 上的 `locomotion.service` 采集 IMU 的机器狗。
其他芯片、X5 独立采集或不同服务架构不能直接套用驱动部署步骤。

如果只需要在旧驱动下停服务后做芯片实验，直接看第 8 节：`imu_diag` 已支持直接修改量程和 ODR，无需更新驱动。

## 1. 先区分两个交付物

| 交付物 | 在哪里编译 | 用途 |
| --- | --- | --- |
| `imu_reg_tool` | 目标狗的 S100，直接 g++ | 读取配置，发送在线调参请求；无需 ROS、Aorta SDK 或 Python 包 |
| 带调参接口的 `locomotion_exec` | 配好 vita-robot 构建环境的 Linux 开发机 | 由原有 IMU 驱动执行寄存器写入，并同步量程换算、采样周期/VQF |

**只拷贝并编译工具，不能给旧驱动增加在线调参能力。**
如果目标狗已经安装兼容驱动并开启接口，只需第 2～4 节；否则还要完成第 5 节的一次性驱动部署。
首次部署会重启服务，之后逐项调参不需要重启。

截至 2026-09-20：客户端及模拟测试通过，IMU 库 ARM64 Bazel 构建通过；
本节描述此前 socket 方案，真实 IMU 在线写入仍未验收。后续选定的启动配置方案已完成完整运控构建和 199 静态验收，
匹配 85ef4703b 发布版的安装包与完整文档见 [启动配置指南](STARTUP_CONFIG_GUIDE.md)，不能跨版本通用。
新代码仍在本地，不能只从 GitHub main 下载就认为包含了本次功能。

## 2. 把整个工具文件夹复制到另一只狗

当前 Mac 上的来源：

```text
/Users/yilunhuang/vita-project/Vita_Repo/MySensorTools/imu/imu_reg_tools
```

复制整个文件夹，至少保留 `imu_reg_tool.cpp`、`imu_tuning.h`、`imu_tuning_socket.h`；
推荐连 README、测试和其他头文件一起复制。无需复制整个 MySensorTools。

在 Mac 终端执行，先把下方 SSH 别名改成目标狗的 **S100** 连接配置：

```bash
IMU_DOG='替换为目标狗的S100-SSH别名'
ssh "$IMU_DOG" 'hostname; uname -m; mkdir -p /app/imu'
scp -r /Users/yilunhuang/vita-project/Vita_Repo/MySensorTools/imu/imu_reg_tools \
  "$IMU_DOG":/app/imu/
ssh "$IMU_DOG"
```

后续狗端命令假设使用 root。若 S100 只能通过 X5 访问，请使用已有 ProxyJump/SSH 别名；
不要把只能登录 X5 的外网地址误当成 S100。连接方式因狗而异，不套用 199 的地址。
若目标已有同名工具，先保存旧目录，再复制新版本，避免混用文件。

## 3. 在目标 S100 编译客户端

以下命令在目标狗 **S100** 上执行：

```bash
cd /app/imu/imu_reg_tools
uname -m                         # S100 应为 aarch64
g++ --version
g++ -std=c++17 -O2 -Wall -Wextra imu_reg_tool.cpp -o imu_reg_tool
./imu_reg_tool --help
```

199 已用 GCC 11 验证。若提示 `g++: command not found`，Ubuntu/Debian 系统可先安装：

```bash
apt-get update
apt-get install -y g++
```

不需要 `pip install`，也不需要在 Mac 上启动 Docker。不要把 Mac 编译的程序直接拷给 S100。
可选的模拟回归测试（不访问真实 IMU）：

```bash
python3 tests/test_cli.py
```

需要 Python 3 标准库和 C++ 编译器。当前应显示 141 项配置/异常用例通过及 CLI 测试通过。

## 4. 判断是否已具备在线调参条件

```bash
cat /app/version_info.txt
systemctl show locomotion.service -p ActiveState -p MainPID -p User
systemctl cat locomotion.service
ls -l /run/vita-imu-tuning.sock
./imu_reg_tool show
```

- `show` 返回 ODR、量程、滤波器及寄存器值：通信与配置读取成功，可以继续第 6 节。
- `runtime tuning endpoint unavailable`：可能未部署适配驱动、未启用接口、服务未运行或路径不符，先处理第 5 节。
- 权限错误：客户端需要与服务使用相同 UID；当前 S100 模板为 root。不要通过开放 socket 权限绕过检查。
- 不能只凭 socket 文件存在就判断可用，旧文件也可能残留；以 `show` 成功为准。

## 5. 首次驱动编译和部署（仅旧驱动需要）

### 5.1 准备配套源码

当前驱动改动在本地独立 worktree：

```text
/Users/yilunhuang/vita-project/Vita_Repo/vita-robot-imu-tuning
分支：feat/imu-runtime-tuning-20260920
基线：master d58507ce79
```

改动尚未提交/推送。迁移到编译服务器时必须带上未提交修改和新增文件；
仅 `git clone` 或切换上述基线不会获得本次功能。

核心改动位于 `src/middleware/sensor/imu/`：

- `imu.cpp`、`imu.h`、`BUILD.bazel`：驱动运行时接口、动态量程与周期同步。
- `imu_tuning.h`、`imu_tuning_socket.h`、`imu_tuning_vqf.h`：配置、通信和 VQF 周期切换。
- `vqf/vqf/cpp/vqf.cpp`：修复测试发现的两个数组初始化越界。
- `test/` 内新增测试、说明及 BUILD 目标：用于重复验证。

优先在内存足够、已配置项目依赖和私有仓库访问权限的 Linux 开发机编译。
先核对目标狗版本；如果明显落后于 master，需要评估将补丁移植到其发布分支，
或使用经验证的配套版本升级。不能因为 ARM64 架构相同就直接覆盖旧运控程序。

### 5.2 编译命令

在包含完整改动的 vita-robot 源码根目录，使用项目开发环境和 Bazel 7.6.1：

```bash
# 仅验证 IMU 库；libimu.a 不能单独替换狗上的运行中驱动
bazel build //src/middleware/sensor/imu:imu \
  --define=HW_PLATFORM=s100 --jobs=2

# 编译实际持有 IMU 的运控程序
bazel build //src/application/locomotion:locomotion_exec \
  --define=HW_PLATFORM=s100 --jobs=2
```

该源码的默认配置为 ARM64。若开发环境覆盖了平台，需确认使用 `--config=aarch64`。
降低并发不保证内存足够；完整运控依赖较多，不建议在内存不足的 Mac 上继续尝试。
完整构建成功后的目标是：

```text
bazel-bin/src/application/locomotion/locomotion_exec
```

新 binary 及其运行库、配置、消息接口和模型必须与目标狗匹配。具体安装包按该狗版本的部署流程生成。
本文不提供把最新 master 二进制直接覆盖旧版本的通用命令，因为该组合尚未验证。
**如果没有匹配的构建产物，停在这里，不能通过直接写 SPI 代替驱动适配。**

### 5.3 安装兼容驱动后，启用接口

先保留旧二进制、相关依赖及服务配置作为回退版本。按已核对的部署流程安装新版本后，
确认机器人处于可重启运控的静止状态，再在目标 S100 执行：

```bash
systemctl edit locomotion.service
```

在编辑器的有效区域加入以下内容，保留已有设置：

```ini
[Service]
Environment="VITA_IMU_TUNING_SOCKET=/run/vita-imu-tuning.sock"
```

然后执行一次：

```bash
systemctl daemon-reload
systemctl restart locomotion.service
systemctl show locomotion.service -p ActiveState -p MainPID
cd /app/imu/imu_reg_tools
./imu_reg_tool show
```

只在终端 `export VITA_IMU_TUNING_SOCKET=...` 不会让已运行的 systemd 服务获得这个变量。
当前 master 启动脚本会继承 systemd 环境；其他版本需核对其启动脚本是否清除了变量。
如果采用自定义 socket 路径，客户端必须使用相同路径：

```bash
./imu_reg_tool --socket /run/自定义名称.sock show
```

首次安装后先做静态参数读写、恢复以及 IMU 数据新鲜度/单位/姿态检查，再进行行走实验。
`show` 只能证明配置读取成功，不能单独证明 IMU 数据链路正常。

## 6. 保存基线，逐项调参

```bash
cd /app/imu/imu_reg_tools
./imu_reg_tool show
IMU_BASELINE="before_test_$(date +%Y%m%d_%H%M%S).conf"
./imu_reg_tool save "$IMU_BASELINE"
echo "$IMU_BASELINE"
systemctl show locomotion.service -p MainPID
```

保存文件名，后续恢复时使用同一个文件。文件名已存在会拒绝覆盖；不要删除唯一的测试前备份。
新的终端不会自动保留 `IMU_BASELINE` 变量，需重新赋值为实际保存文件名。

以下是可单独选用的命令，**不是一组应连续执行的推荐参数**：

| 功能 | 示例命令 | 可选值 |
| --- | --- | --- |
| 加速度 ODR | `./imu_reg_tool set accel-odr 208` | 52 / 104 / 208 / 416 / 833 Hz |
| 陀螺仪 ODR | `./imu_reg_tool set gyro-odr 208` | 同上 |
| 同时设置 ODR | `./imu_reg_tool odr both 208` | 同上 |
| 加速度量程 | `./imu_reg_tool set accel-range 8` | ±2 / 4 / 8 / 16 g |
| 陀螺仪量程 | `./imu_reg_tool set gyro-range 1000` | ±125 / 250 / 500 / 1000 / 2000 / 4000 dps |
| 加速度 LPF2 开关 | `./imu_reg_tool set accel-lpf on` | on / off |
| 加速度 LPF2 带宽 | `./imu_reg_tool set accel-lpf-div 10` | ODR 除以 4 / 10 / 20 / 45 / 100 / 200 / 400 / 800 |
| 陀螺仪 LPF1 开关 | `./imu_reg_tool set gyro-lpf on` | on / off |
| 陀螺仪 LPF1 带宽编码 | `./imu_reg_tool set gyro-lpf-ftype 6` | 0～7；实际带宽随 ODR 变化 |
| 陀螺仪 HPF 开关 | `./imu_reg_tool set gyro-hpf on` | on / off |
| 陀螺仪 HPF 截止频率 | `./imu_reg_tool set gyro-hpf-hz 0.016` | 0.016 / 0.065 / 0.260 / 1.040 Hz |

带宽设置与开关独立：首次开启滤波器时先设带宽，再开启；只修改带宽不会自动打开滤波器。

每轮建议顺序：保存/确认基线 → 改一个参数 → `show` 回读 → 静止观察到稳定 →
操作者执行相同路线/速度的行走对比 → 恢复基线，再测下一项。工具不发送行走命令。

注意比较条件：

- 芯片 ODR 不等于软件输出率。任一 ODR 为 52 Hz 时，本实现的驱动/VQF 改为 50 Hz；其余保持 100 Hz。
- 开启低通可能改变控制反馈的延迟；HPF 会改变低频角速度内容，不能仅凭配置写入成功判定行走效果。
- HPF 0.016 Hz 的参考稳定时间约 45 秒；仍需观察实际静态输出，不是等待固定时间后必然可用。
- 量程越大并不表示测量越准确。每次记录当前设置与测试条件，便于比较。

## 7. 恢复参数与异常处理

```bash
./imu_reg_tool restore "$IMU_BASELINE"
./imu_reg_tool show
systemctl show locomotion.service -p MainPID
```

正常调参/恢复不应改变服务 PID。`restore` 恢复工具管理的十项参数，不复位芯片。
当前参数是易失配置，重启驱动会恢复驱动默认值，且不会自动加载保存文件。
其他狗的备份不能代替这只狗自己的测试前基线。

| 提示或现象 | 处理 |
| --- | --- |
| endpoint unavailable | 核对兼容驱动、服务状态、启用环境变量和路径 |
| reply timeout / outcome unknown | 写入结果未知，先 `show` 核对，不要连续盲目重试 |
| original settings restored | 本次修改失败且寄存器回滚成功，查明原因再试 |
| ROLLBACK FAILED / acquisition synchronization failed | 采集已停止或状态不确定，不做行走对比；修复并重新初始化驱动后验收 |
| 编译提示头文件缺失 | 确认复制了完整文件夹，不是只有 cpp 文件 |
| Exec format error | 二进制架构不匹配；在目标 S100 原生编译客户端 |

需要撤销整套驱动适配时，恢复事先备份的匹配版本；用 `systemctl edit locomotion.service`
仅移除本次添加的环境变量，保留其他 override 配置，再 daemon-reload 并重启验收。
不要用删除所有 service override 的方式回退一个环境变量。

## 8. 不更新驱动：用 imu_diag 修改量程和 ODR

这条路径不需要新运控程序、socket 或环境变量，独立 cpp 即可编译。
在 S100 上执行，服务名以实际持有 SPI 的服务为准：

```bash
cd /app/imu/imu_reg_tools
g++ -std=c++17 -O2 -Wall -Wextra imu_diag.cpp -o imu_diag

# 静止且允许停止运控后执行；不要在行走中停止服务
systemctl stop locomotion.service
systemctl is-active locomotion.service
# 必须确认 inactive；如果仍有其他进程持有 SPI，应先停止该进程

# 记录测试前配置
./imu_diag /dev/spidev0.0 range show
./imu_diag /dev/spidev0.0 odr show

# 选一项修改，例如两个传感器都改成 208 Hz
./imu_diag /dev/spidev0.0 odr both 208
# 可替换为 odr accel 208 或 odr gyro 208，分别修改
# ODR 可选：52 / 104 / 208 / 416 / 833 Hz

# 量程命令也可独立使用
./imu_diag /dev/spidev0.0 range accel 8
./imu_diag /dev/spidev0.0 range gyro 1000

./imu_diag /dev/spidev0.0 odr show
./imu_diag /dev/spidev0.0 range show
./imu_diag /dev/spidev0.0 bsample 20
# Ctrl+C 退出监控后：
./imu_diag /dev/spidev0.0 restore
systemctl start locomotion.service
systemctl is-active locomotion.service
```

以上示例量程和 ODR 可分别选用，不要求一次修改全部参数。
ODR 写入保留量程/滤波位，写后回读；失败时尝试恢复修改前设置。
`restore` 会复位芯片并恢复默认 104 Hz、±4g、±250dps，不是任意历史参数的备份恢复。

验证成功的含义是寄存器写入并回读一致、独立监控可读取数据；不等于测得了实际芯片输出频率。
监控参数 `20` 仅控制工具读取频率。静止时观察加速度模长接近 1g、角速度接近零，允许实际偏置和噪声。
每次修改前退出监控，改完后重新启动监控，让工具重新读取当前量程换算系数。

原驱动重新启动会复位并写回默认参数。因此本流程可验证芯片量程/ODR配置，
不能用来保持自定义参数启动旧驱动做行走对比。保持服务运行的调参仍使用配套新驱动和 `imu_reg_tool`。

详细实现与参数说明见同目录 README.md。指南中的真实芯片写入/服务停止命令未由助手执行。
