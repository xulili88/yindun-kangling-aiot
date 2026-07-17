# L2 阶段总结与复现操作文档：ESP32-C5 Wi-Fi CSI / esp-radar 验证

## 1. 阶段结论

本 L2 阶段已经完成。

完成标准如下：

- ESP-IDF v5.5.2 环境可用。
- 已下载并使用乐鑫 `esp-csi` 官方仓库。
- 已选择 `examples/esp-radar/console_test` 作为当前 Wi-Fi CSI / esp-radar 主线验证工程。
- ESP32-C5 开发板可以成功烧录该示例固件。
- 固件可以持续输出 `CSI_DATA` 和 `RADAR_DADA` 数据。
- 官方 `esp_csi_tool.py` 可视化工具可以正常打开并接收数据。
- 可视化界面已经能显示 `Raw data`、`Radar model`、`someone / none`、`move / static` 等状态。
- 人在手机热点和 ESP32-C5 之间运动时，系统可以检测到人体存在和运动扰动。

当前未完全完成的是“无人/有人静止/有人运动”的精细训练与稳定调参。这不影响 L2 通过，因为训练稳定性属于下一阶段优化内容。

当前阶段可以在项目记录中表述为：

```text
已完成 ESP32-C5 基于乐鑫 esp-csi / esp-radar 示例的 Wi-Fi CSI 数据采集、串口输出、可视化工具联调和人体运动扰动初步验证。当前已能观察到 CSI 子载波幅值和 Radar model 状态变化，后续将继续进行空场训练、阈值标定和静止状态误报优化。
```

## 2. 当前硬件与软件信息

硬件：

```text
开发板：ESP-SensairShuttle / ESP32-C5
连接方式：USB-C 连接电脑
当前串口：COM17
Wi-Fi 源：手机热点
热点名称：vivo
热点密码：88888888
```

软件：

```text
ESP-IDF：D:\esp\esp-idf-v5.5.2
ESP-IDF Python 环境：C:\Users\HP\.espressif\python_env\idf5.5_py3.13_env
项目根目录：E:\iot
esp-csi 仓库目录：E:\iot\esp_projects\esp-csi
当前示例工程：E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test
可视化工具目录：E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools
```

## 3. 第一次搭环境需要安装的软件

如果换电脑，需要先完成这些软件安装。

### 3.1 安装 VS Code

下载地址：

```text
https://code.visualstudio.com/Download
```

Windows 建议选择 `System Installer`，不要选 `User Installer`。

安装时建议勾选：

- 创建桌面快捷方式
- 将“通过 Code 打开”添加到文件右键菜单
- 将“通过 Code 打开”添加到文件夹右键菜单
- 添加到 PATH

安装完成后重启电脑。

### 3.2 安装 ESP-IDF 插件

打开 VS Code，进入扩展页面，搜索：

```text
Espressif IDF
```

安装乐鑫官方 ESP-IDF 插件。

### 3.3 安装 ESP-IDF v5.5.2

在 VS Code 中按 `Ctrl + Shift + P`，输入：

```text
ESP-IDF: Configure ESP-IDF
```

选择下载 ESP-IDF，版本选择：

```text
v5.5.2
```

推荐安装路径：

```text
D:\esp\esp-idf-v5.5.2
```

不要使用中文路径。

## 4. 下载 esp-csi 官方仓库

如果本地没有 `esp-csi`，打开 PowerShell，运行：

```powershell
cd E:\iot\esp_projects
git clone https://github.com/espressif/esp-csi.git
```

下载完成后，当前主线工程路径为：

```text
E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test
```

## 5. 设置 ESP-IDF 环境

每次新开 PowerShell 后，如果要编译、烧录或运行工具，建议先通过以下命令加载 ESP-IDF 环境：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py --version"
```

看到类似输出即可：

```text
ESP-IDF v5.5.2
```

## 6. 编译 console_test 工程

运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py set-target esp32c5"
```

然后编译：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py build"
```

编译成功会看到类似：

```text
Project build complete
```

## 7. 连接开发板与确认 COM 口

1. 用 USB-C 线把 ESP32-C5 开发板连接电脑。
2. 打开设备管理器。
3. 查看“端口 COM 和 LPT”。
4. 当前本机识别到的是：

```text
COM17
```

如果不是 COM17，后续命令中的 `COM17` 要改成实际端口号。

注意：这块板子只有 `BOOT` 和 `PWR`。`PWR` 是电源键，不是复位键。烧录时不要把它当作 reset 使用。

## 8. 烧录固件

这块板子用 `idf.py flash` 时可能因为自动复位不稳定而失败。因此当前推荐使用已经验证成功的手动烧录方式。

### 8.1 进入下载模式

操作顺序：

1. 先拔掉开发板 USB。
2. 按住 `BOOT` 不松。
3. 插上 USB。
4. 松开 `BOOT`。
5. 确认设备管理器里 COM 口出现。

不要按 `PWR` 进入下载模式。按 `PWR` 可能导致 COM 口消失。

### 8.2 执行烧录命令

运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\build'; python -m esptool --chip esp32c5 -p '\\.\COM17' -b 115200 --before no_reset --after hard_reset --no-stub write_flash '@flash_args'"
```

烧录成功后，拔掉 USB，再重新插上 USB。正常运行时不要按住 `BOOT`。

## 9. 查看串口输出

如果只是想确认固件在运行，可以打开监视器：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 monitor"
```

正常现象：

```text
CSI_DATA,...
RADAR_DADA,...
valid_len: 104
```

看到这些就说明 ESP32-C5 已经在采集和输出 CSI / Radar 数据。

退出监视器：

```text
Ctrl + ]
```

注意：运行可视化工具前，必须关闭 `idf.py monitor`、XCOM、VS Code 串口监视器等占用 COM17 的程序。

## 10. 手机热点设置

当前使用手机热点临时代替路由器。可以这样设置：

```text
热点名称：vivo
热点密码：88888888
频段：优先 2.4 GHz
自动关闭热点：关闭
```

如果手机支持“最大兼容性”，建议打开。这样通常更容易使用 2.4 GHz，兼容性更好。

摆放建议：

```text
手机热点  <---- 1.5 米到 3 米 ---->  ESP32-C5
```

人体测试时，人最好站在或坐在手机和 ESP32-C5 中间，而不是只坐在开发板旁边。

## 11. 安装可视化工具依赖

进入工具目录：

```powershell
cd E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools
```

安装依赖：

```powershell
& 'C:\Users\HP\.espressif\python_env\idf5.5_py3.13_env\Scripts\python.exe' -m pip install -r 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools\requirements.txt'
```

已经安装并验证过的依赖包括：

```text
pandas
numpy
PyQt5
pyqtgraph
pyserial
scipy
```

验证命令：

```powershell
& 'C:\Users\HP\.espressif\python_env\idf5.5_py3.13_env\Scripts\python.exe' -c "import pandas, numpy, serial, PyQt5, pyqtgraph, scipy; print('CSI GUI dependencies OK')"
```

如果输出：

```text
CSI GUI dependencies OK
```

说明依赖正常。

## 12. 打开可视化工具

确保没有其他程序占用 COM17，然后运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools'; python esp_csi_tool.py -p COM17"
```

正常会弹出窗口：

```text
ESP_CSI_TOOL
```

如果窗口打开并出现波形、日志、Radar model，说明工具运行成功。

## 13. 在可视化工具中连接 Wi-Fi

窗口左上角 `Raw data` 区域有路由器连接配置：

```text
ssid
password
connect / disconnect
```

填写：

```text
ssid：vivo
password：88888888
```

点击连接。连接成功后按钮会显示：

```text
disconnect
```

这表示当前已经连接，点击它才会断开。

日志区如果持续出现：

```text
valid_len: 104
```

说明 CSI 数据持续有效。

## 14. 可视化界面怎么看

### 14.1 Raw data

`subcarrier amplitude` 是 Wi-Fi CSI 子载波幅值。

人体移动、遮挡、靠近、远离，都会影响 Wi-Fi 信道，从而让子载波幅值发生变化。

`RSSI` 是接收信号强度。它比 CSI 粗糙，只能作为参考。

`wave filtering` 是滤波选项，勾选后曲线更平滑，适合看整体趋势。

### 14.2 Radar model

右上角显示当前模型判断，例如：

```text
none static
someone move
someone static
```

含义：

```text
none：当前判断无人
someone：当前判断有人
static：当前判断没有明显运动
move：当前判断有人体运动
```

图中的曲线：

```text
wander：人体存在相关特征
wander_someone_threshold：判断有人相关阈值
jitter：运动扰动相关特征
jitter_move_threshold：运动判断相关阈值
```

注意：界面上看到的紫色 `jitter_move_threshold` 不是唯一判断条件。示例程序内部还有训练得到的隐藏阈值，所以可能出现“绿色曲线低于紫色线但仍显示 move”的情况。这属于官方示例的判定逻辑特性，不是板子坏了。

### 14.3 Statistics

`Move Count` 表示某一分钟、小时或天内检测到运动的次数。

右侧表格：

```text
room：none / someone
human：static / move
spend_time：该状态持续时间
```

右侧表格是历史记录，当前状态主要看 `Radar model` 图上方的状态文字。

## 15. 当前已完成截图建议

建议保存以下截图：

```text
L2_01_CSI_DATA串口输出成功.png
L2_02_esp_csi_tool可视化工具运行成功.png
L2_03_CSI检测到有人运动.png
L2_04_有人状态持续记录.png
L2_05_运动峰值jitter变化.png
```

截图重点：

- 终端中能看到 `CSI_DATA`、`RADAR_DADA` 或 `valid_len: 104`。
- 可视化工具中能看到 `Raw data` 和 `Radar model`。
- 人体运动时 `jitter` 出现明显峰值。
- 状态能从 `none` 变化到 `someone` 或 `move`。

## 16. 明天训练时的标准流程

训练暂时放到下一次做。推荐流程如下。

### 16.1 固定环境

训练前先固定：

```text
手机热点不要拿在手里，放在桌面一端
ESP32-C5 放在桌面另一端
手机和 C5 距离 1.5 米到 3 米
USB 线不要晃
桌子尽量不要震动
旁边不要有人走动
```

### 16.2 空场训练

1. 人离开手机和 C5 中间区域。
2. 等 5 秒。
3. `Add` 不勾选。
4. `duration` 设置为：

```text
00:00:10
```

5. 点击 `Train` 区域的 `start`。
6. 训练期间不要碰手机、C5、USB 线和桌子。
7. 训练结束后等 3 到 5 秒。

### 16.3 调参建议

初始参数：

```text
someone sensitivity：0.20
move sensitivity：0.20
filter outliers：5 和 2
```

如果静止也一直显示 `move`，降低运动灵敏度：

```text
move sensitivity：0.10
```

如果仍然误报：

```text
move sensitivity：0.05
filter outliers：5 和 4
```

如果仍然一直 `move`，可以在左上角 `custom` 输入框发送：

```text
radar --predict_move_threshold 0.20
```

还不行再试：

```text
radar --predict_move_threshold 0.40
```

### 16.4 三组验证截图

明天训练后建议补齐三组标准截图：

```text
L2_06_空场训练后none_static.png
L2_07_有人进入后someone_move.png
L2_08_有人静止测试someone_static或误报记录.png
```

如果 `someone static` 不稳定，可以如实记录：

```text
在手机热点 + 单 C5 条件下，静止状态存在 move 误报，后续通过固定路由器、延长训练时长、优化阈值和引入 LD2410D 辅助校验降低误报。
```

## 17. 常见问题

### 17.1 `ModuleNotFoundError: No module named 'pandas'`

说明可视化工具依赖没装。运行：

```powershell
& 'C:\Users\HP\.espressif\python_env\idf5.5_py3.13_env\Scripts\python.exe' -m pip install -r 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools\requirements.txt'
```

### 17.2 `COM17 is busy`

说明串口被占用。关闭：

- VS Code 串口监视器
- XCOM
- `idf.py monitor`
- 其他正在使用 COM17 的窗口

然后重新运行可视化工具。

### 17.3 进入下载模式后 COM17 消失

这块板子不要把 `PWR` 当 reset 用。

推荐方式：

```text
按住 BOOT
插上 USB
松开 BOOT
运行烧录命令
```

### 17.4 一直显示 none

通常是摆放问题。

人体要站在：

```text
手机热点 和 ESP32-C5 之间
```

而不是只坐在开发板旁边。

### 17.5 一直显示 move

通常是训练基线不干净、手机或线在动、桌面震动，或者 move 阈值偏低。

处理顺序：

```text
重新做空场训练
降低 move sensitivity
增大 filter outliers
必要时手动提高 predict_move_threshold
```

## 18. L2 阶段给项目文档/PPT的总结文字

可以直接使用：

```text
本阶段基于乐鑫 ESP32-C5 开发板和 esp-csi 官方仓库，完成了 esp-radar/console_test 示例工程的编译、烧录与运行。系统通过手机热点临时代替路由器，ESP32-C5 连接热点后采集 Wi-Fi CSI 数据，并通过官方 ESP_CSI_TOOL 实时显示子载波幅值、RSSI 和 Radar model 状态。实验中已观察到人体进入与运动会引起 CSI 波形和 jitter 特征明显变化，系统能够输出 someone/move 等状态。当前已完成 Wi-Fi CSI 主感知链路的最小闭环验证，后续将继续进行空场训练、阈值标定、静止误报优化，并接入 LD2410D 毫米波雷达作为辅助校验。
```

