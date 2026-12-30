# 小甲操作手册：ESP32-C5、Wi-Fi CSI 主线与最终固件

适用成员：小甲  
最终职责：保管唯一 ESP32-C5，保证 Wi-Fi CSI 主线可重复运行，向其他成员交付真实数据、固件和统一状态。  
当前起点：L2 已完成，L3 已完成大部分；不需要重做 hello_world，先完成三状态训练和真实数据留档。

当前若暂缓 LD2410D：你仍按本手册推进 CSI 主线；第 10 节只保留雷达接口桩，不接线、不烧录雷达测试固件。你临时接管小乙的 CSI 参数记录任务，把空场、活动、静止三组阈值和误报整理后交给小丙。

---

## 0. 你最终必须交付什么

按顺序交付以下内容：

1. ESP32-C5 能稳定运行乐鑫 `esp-radar/console_test`。
2. 空场、有人活动、有人静止三种状态的训练记录和真实 `RADAR_DADA` 数据。
3. 一套任何队员都能照着重新烧录的命令。
4. 按统一协议输出的 CSI 状态。
5. MQTT 上报能力。
6. 给小乙预留的 LD2410D UART 接口。
7. 最终可演示固件、Git commit、截图、日志和恢复方法。

你不能等待其他成员完成后再开始。小乙、小丙、小丁需要你尽早提供真实 CSI 样本。

---

## 1. 硬件和文件清单

你保管：

- ESP-SensairShuttle / ESP32-C5 开发板 1 套。
- USB-C 数据线。
- 手机热点或固定路由器。
- 后续接雷达时使用的 1.0 mm 4Pin 转杜邦线。

本机现有路径：

```text
ESP-IDF：D:\esp\esp-idf-v5.5.2
项目根目录：E:\iot
CSI 工程：E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test
CSI 工具：E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools
CSI 桥接：E:\iot\tools\csi_bridge\bridge.py
仪表盘：E:\iot\tools\local_dashboard
当前串口：COM17
```

---

## 2. 第一次换电脑时安装环境

当前电脑已经装好，可以跳到第 3 节。换电脑时逐项执行。

### 2.1 安装 VS Code

1. 打开 `https://code.visualstudio.com/Download`。
2. 下载 Windows `System Installer`。
3. 安装时勾选：
   - 添加到 PATH。
   - 文件右键“通过 Code 打开”。
   - 文件夹右键“通过 Code 打开”。
4. 安装完成后重启电脑。

### 2.2 安装 Git

1. 打开 `https://git-scm.com/download/win`。
2. 下载并安装。
3. 打开 PowerShell，输入：

```powershell
git --version
```

能显示版本号才继续。

### 2.3 安装 ESP-IDF v5.5.2

1. VS Code 按 `Ctrl+Shift+X`。
2. 搜索并安装 `Espressif IDF`。
3. 按 `Ctrl+Shift+P`。
4. 运行 `ESP-IDF: Configure ESP-IDF extension`。
5. 选择安装 ESP-IDF。
6. 版本选择 `v5.5.2`。
7. 安装路径使用：

```text
D:\esp\esp-idf-v5.5.2
```

8. 安装完成后打开 PowerShell 验证：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; idf.py --version"
```

预期包含：

```text
ESP-IDF v5.5.2
```

### 2.4 获取团队仓库

```powershell
cd E:\
git clone https://github.com/xulili88/yindun-kangling-aiot.git iot
cd E:\iot
```

如果 `esp-csi` 子目录缺失，再执行：

```powershell
cd E:\iot\esp_projects
git clone https://github.com/espressif/esp-csi.git
```

---

## 3. 每次开始工作前固定检查

### 3.1 同步代码

不要在有未保存修改时直接拉取。先查看：

```powershell
cd E:\iot
git status
```

确认自己的文件已提交或备份后再执行：

```powershell
git pull
```

### 3.2 插开发板

1. 用 USB-C 连接开发板和电脑。
2. 不要按 `PWR` 进入下载模式。
3. 打开设备管理器。
4. 查看“端口（COM 和 LPT）”。
5. 记录端口，当前通常为 `COM17`。

如果端口变化，后续命令中的 COM17 全部改成真实端口。

### 3.3 检查串口是否被占用

以下程序不能同时使用 COM17：

- ESP_CSI_TOOL。
- `idf.py monitor`。
- XCOM / SSCOM。
- VS Code 串口监视器。
- `tools/csi_bridge/bridge.py`。

执行某项任务前，只保留该任务需要的一个串口程序。

---

## 4. 确认当前 CSI 固件仍能编译

打开 PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py set-target esp32c5; idf.py build"
```

看到以下内容才算通过：

```text
Project build complete
```

如果只是修改了文档或 Python，不需要每天重新烧录；如果修改了 C 代码，必须重新编译和烧录。

---

## 5. 烧录开发板

### 5.1 优先尝试普通烧录

先关闭所有串口工具：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 -b 115200 flash"
```

### 5.2 普通烧录失败时使用已验证方法

1. 拔下 USB。
2. 按住 `BOOT`。
3. 插入 USB。
4. 松开 `BOOT`。
5. 确认 COM17 再次出现。
6. 执行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\build'; python -m esptool --chip esp32c5 -p '\\.\COM17' -b 115200 --before no_reset --after hard_reset --no-stub write_flash '@flash_args'"
```

7. 烧录成功后拔掉 USB，再正常插入，不要按 BOOT。

### 5.3 保存烧录证据

截图命名：

```text
A_01_console_test编译成功.png
A_02_console_test烧录成功.png
```

---

## 6. 打开官方 CSI 可视化工具

### 6.1 安装依赖，只做一次

```powershell
& 'C:\Users\HP\.espressif\python_env\idf5.5_py3.13_env\Scripts\python.exe' -m pip install -r 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools\requirements.txt'
```

### 6.2 设置手机热点

当前可用设置：

```text
热点名称：vivo
热点密码：88888888
频段：2.4 GHz 或最大兼容性
自动关闭热点：关闭
```

摆放：

```text
手机热点 <---- 1.5 到 3 米 ----> ESP32-C5
```

手机和开发板固定放置，训练和测试过程中不能拿起手机、移动开发板或晃动 USB 线。

### 6.3 启动工具

先关闭 monitor、XCOM 和 CSI bridge：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools'; python esp_csi_tool.py -p COM17"
```

工具中输入 SSID 和密码，点击 `connect`。

成功标志：

- 按钮变成 `disconnect`。
- 日志持续出现有效数据。
- Raw data 和 Radar model 曲线更新。

---

## 7. 完成三状态标准训练

这是你现在最优先的任务。

### 7.1 测试环境固定

在纸上或文档中记录：

```text
测试房间：
手机位置：
C5 位置：
两者距离：
人体测试位置：
门窗状态：
风扇/空调状态：
日期时间：
```

拍一张全景照片，命名：

```text
A_03_CSI测试环境全景.jpg
```

### 7.2 空场训练

1. 人离开手机与 C5 中间区域。
2. 确保房间内无人走动。
3. `delay` 设置为 `00:00:10`。
4. `duration` 第一轮设置为 `00:00:30`。
5. `add` 不勾选。
6. 点击 `start`。
7. 点击确认后，在 10 秒内离开。
8. 训练期间不要碰任何设备。
9. 训练结束后等待 5 秒。
10. 截图 wander 阈值、jitter 阈值和当前状态。

截图：

```text
A_04_空场训练完成.png
```

### 7.3 验证无人

1. 保持空场 60 秒。
2. 观察是否大部分时间为 `none/static`。
3. 记录是否错误出现 `someone` 或 `move`。
4. 保存 60 秒录屏。

结果记录：

```text
无人 60 秒内：
none 持续时间：
误报 someone 次数：
误报 move 次数：
```

### 7.4 验证有人活动

1. 人走到手机与 C5 中间。
2. 正常走动、挥手或改变位置 60 秒。
3. 观察 `someone/move`。
4. 观察 `waveform_jitter` 是否出现峰值。
5. 保存截图和录屏。

```text
A_05_有人活动状态.png
```

### 7.5 验证有人静止

1. 人坐在固定位置。
2. 先正常活动 10 秒，让系统确认有人。
3. 然后保持静坐 60 秒。
4. 正常呼吸，但不要刻意挥手。
5. 观察是否从 `move` 变成 `static`。
6. 如果仍一直 `move`，如实记录，不要修改截图。

```text
A_06_有人静止状态.png
```

### 7.6 静止一直显示 move 时调参

按顺序一次只改一项：

1. 重新空场训练，duration 改为 60 秒。
2. `move sensitivity` 从 `0.20` 降到 `0.10`。
3. 仍误报时降到 `0.05`。
4. 将 filter outliers 从 `5/2` 调成 `5/4`。
5. 每次修改后重新做无人、活动、静止三组 60 秒测试。

不要为了让截图好看同时乱改多个参数，否则无法知道哪个参数有效。

---

## 8. 导出真实 CSI 数据给其他成员

### 8.1 关闭官方工具

先关闭 ESP_CSI_TOOL，确保 COM17 空闲。

### 8.2 创建原始日志目录

```powershell
New-Item -ItemType Directory -Force 'E:\iot\testdata\raw' | Out-Null
```

### 8.3 保存串口日志

打开 ESP-IDF monitor：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 monitor | Tee-Object -FilePath 'E:\iot\testdata\raw\csi_session.log'"
```

分别进行：

1. 空场 60 秒。
2. 有人活动 60 秒。
3. 有人静止 60 秒。

每次场景开始前在纸上记下系统时间。完成后按 `Ctrl+]` 退出。

更推荐每个场景单独录制一次，分别命名：

```text
csi_empty.log
csi_active.log
csi_still.log
```

### 8.4 运行 CSI bridge 生成 JSON

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17"
```

看到：

```text
RADAR_DADA -> csi_state=... presence=... motion=...
```

才算成功。

### 8.5 启动仪表盘验证

另开 PowerShell：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

浏览器打开：

```text
http://127.0.0.1:8088
```

顶部必须显示：

```text
CSI 已连接
```

### 8.6 交付给小乙和小丙

交付：

- 三种场景的原始日志。
- 三种状态截图。
- 当前训练参数。
- 当前 Git commit。
- 测试环境照片。

交付消息模板：

```text
CSI 数据交付 v1
Git commit：
测试日期：
热点与 C5 距离：
训练 duration：
someone sensitivity：
move sensitivity：
filter outliers：
文件：csi_empty.log / csi_active.log / csi_still.log
已知问题：
```

---

## 9. 建立正式固件副本

不要长期直接改官方 `esp-csi` 仓库。L3 验证完成后，创建团队固件副本。

```powershell
Copy-Item -Recurse -Force 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test' 'E:\iot\esp_projects\yindun_c5_firmware'
```

删除副本中的编译目录：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\yindun_c5_firmware'; idf.py fullclean"
```

注意：执行前确认当前工程必须是 `E:\iot\esp_projects\yindun_c5_firmware`，不要在其他 ESP-IDF 工程中误执行清理。

重新编译：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\yindun_c5_firmware'; idf.py set-target esp32c5; idf.py build"
```

如果复制后组件依赖下载失败，保留官方工程继续运行，不要破坏当前可演示版本。

---

## 10. 给雷达预留固件接口

在正式固件 `main` 目录新增 `radar_state.h`，内容：

```c
#pragma once

#include <stdbool.h>
#include "esp_err.h"

typedef struct {
    bool available;
    bool presence;
    bool motion;
    float distance_m;
} radar_state_t;

esp_err_t radar_init(void);
esp_err_t radar_read(radar_state_t *state);
```

新增 `radar_state_stub.c`：

```c
#include <string.h>
#include "radar_state.h"

esp_err_t radar_init(void)
{
    return ESP_OK;
}

esp_err_t radar_read(radar_state_t *state)
{
    if (state == NULL) {
        return ESP_ERR_INVALID_ARG;
    }

    memset(state, 0, sizeof(*state));
    state->available = false;
    state->distance_m = 0.0f;
    return ESP_OK;
}
```

注意：JSON 输出时，`available=false` 的距离必须输出 `null`，不能把结构体中的 `0.0f` 当成真实 0 米。

将文件加入 `main/CMakeLists.txt` 的源文件或保证 `SRC_DIRS "."` 会自动包含。

编译验证：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\yindun_c5_firmware'; idf.py build"
```

这一接口交给小乙，后续小乙提供真实解析代码后替换 `radar_state_stub.c`。

---

## 11. MQTT 开发顺序

不要现在直接把 MQTT 大段代码塞进已经能运行的 CSI 示例。按以下顺序：

1. 小丙先在电脑上建立 Mosquitto。
2. 小丙把 Broker IP、端口、用户名和测试密码私下交给你。
3. 你先在电脑端 CSI bridge 中验证 MQTT 发布。
4. MQTT 消息格式稳定后，再移植到 ESP32-C5。
5. 移植前创建 Git 分支：

```powershell
cd E:\iot
git switch -c feature/csi-firmware-mqtt
```

6. 参考 ESP-IDF 官方示例：

```text
D:\esp\esp-idf-v5.5.2\examples\protocols\mqtt\tcp
```

7. 最终固件发布主题必须符合：

```text
yindun/v1/esp32c5-csi-demo/telemetry
yindun/v1/esp32c5-csi-demo/state
yindun/v1/esp32c5-csi-demo/event
yindun/v1/esp32c5-csi-demo/status
```

8. 遥测每秒最多 1 到 5 次；事件只在状态变化时发布。
9. 不把 Wi-Fi 密码和 MQTT 密码直接写进提交到 Git 的源文件。

---

## 12. 你每天什么时候把板子交给别人

默认开发板由你保管。只有以下情况交接：

- 小乙需要验证 LD2410D 接入 ESP32-C5。
- 小丙需要验证真实 MQTT 固件。
- 小丁需要拍摄最终演示视频。

交接前必须完成：

```text
1. 当前代码已提交。
2. 写下 Git commit。
3. 写下当前烧录固件名称。
4. 写下 COM 口。
5. 写下恢复烧录命令。
6. 确认没有 API Key 或密码留在截图和代码中。
```

交接消息：

```text
开发板交接
交给：
时间：
当前固件：
Git commit：
COM 口：
恢复命令：
禁止操作：不要覆盖固件，除非先提交新 commit
```

---

## 13. 你的完成验收

全部满足才算小甲模块完成：

- [ ] 任何队员能按文档重新编译和烧录。
- [ ] 空场、活动、静止各有 3 轮真实测试。
- [ ] 有原始日志、截图、参数和环境照片。
- [ ] CSI bridge 和仪表盘显示真实数据。
- [ ] 雷达接口 `available=false` 时 CSI 继续运行。
- [ ] MQTT 主题由小丙成功订阅。
- [ ] 断开 MQTT 后本地 CSI 检测不中断。
- [ ] 已提交最终 Git commit 和恢复说明。

---

## 14. 常见错误停止点

### COM17 不存在

先换 USB 数据线和 USB 口，打开设备管理器确认。不要反复烧录。

### COM17 busy

关闭 ESP_CSI_TOOL、monitor、XCOM、VS Code 串口和 bridge。

### 一直 move

这是训练或环境问题。重新空场训练，逐项调整灵敏度和过滤参数。

### 一直 none

确认人位于热点与 C5 的信号路径附近，不是只坐在 C5 旁边。

### 修改代码后编译失败

不要删除官方仓库。先查看你修改的文件和错误第一行；必要时切回最后可运行 commit。

### 雷达尚未接入

保持 `available=false`。不允许用随机数据、固定有人或虚假距离代替。
