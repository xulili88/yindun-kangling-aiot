# 小甲：ESP32-C5 与 Wi-Fi CSI 主线具体操作手册

> 当前版本明确采用 CSI-only 主线并暂缓 LD2410D。小甲只负责开发板、乐鑫 `esp-radar`、三状态训练、真实日志和 CSI 串口输出。四名成员使用不同电脑；小甲通过局域网 HTTP 把实时 CSI JSON 提供给小丙，暂时不要接雷达。

## 1. 你的输入、输出和依赖

【可以立即开始】环境检查、编译烧录、热点连接、三状态训练、保存日志。  
【需要等待小丙】只有“真实 CSI 接入 MQTT/HA”这一步需要等待小丙完成离线 MQTT/HA。  
【需要等待小乙】只有最终调参复测需要等待小乙分析日志；等待时其他工作照常推进。  
【完成后交付】真实日志先交小乙，把实时 JSON 的 HTTP 地址交小丙，截图和结论交小丁。

你的交付物：

```text
E:\iot\testdata\raw\csi_empty.log
E:\iot\testdata\raw\csi_active.log
E:\iot\testdata\raw\csi_still.log
E:\iot\testdata\raw\CSI测试环境记录.md
E:\iot\testdata\raw\CSI参数复测结果.md
E:\iot\tools\local_dashboard\static\dashboard_state.json
编译、烧录、训练、真实运行截图
当前 Git commit 和恢复烧录命令
```

雷达暂缓期间必须保持：

```json
{
  "radar_available": false,
  "radar_presence": null,
  "radar_motion": null,
  "radar_distance_m": null,
  "mode": "csi_only"
}
```

## 2. 第一次环境检查

【前置条件】无。  
【等待他人】不需要。  
【完成后】继续第 3 节，不交付。

PowerShell 依次运行：

```powershell
code --version
git --version
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; idf.py --version"
Test-Path 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'
Test-Path 'E:\iot\tools\csi_bridge\bridge.py'
```

预期：VS Code、Git 能显示版本，ESP-IDF 显示 v5.5.2，两个路径为 `True`。

换电脑时安装：

1. VS Code：`https://code.visualstudio.com/Download`，选择 System Installer。
2. Git：`https://git-scm.com/download/win`。
3. VS Code 安装 Espressif IDF 扩展。
4. ESP-IDF 指定 v5.5.2，路径 `D:\esp\esp-idf-v5.5.2`。

## 3. 每次工作前连接开发板

【前置条件】环境正常。  
【等待他人】不需要。

1. 不接 LD2410D。
2. 用 USB-C 数据线连接 C5。
3. 打开设备管理器，展开“端口（COM 和 LPT）”。
4. 记录端口，当前通常是 `COM17`。
5. 如果端口变化，后面所有 COM17 替换为实际端口。

以下程序不能同时占用 COM17：

```text
ESP_CSI_TOOL
idf.py monitor
XCOM / SSCOM
VS Code 串口监视器
tools/csi_bridge/bridge.py
```

执行某一步前，只保留该步骤需要的一个串口程序。

## 4. 编译和烧录

【前置条件】COM 口已确认。  
【等待他人】不需要。  
【完成后交给】截图最终交小丁。

编译：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py set-target esp32c5; idf.py build"
```

看到 `Project build complete` 后截图为：

```text
A_01_CSI编译成功.png
```

普通烧录：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 -b 115200 flash"
```

普通烧录失败时使用已验证方法：

1. 拔掉 USB。
2. 按住 BOOT，插入 USB，再松开 BOOT。
3. 确认 COM17 重新出现。
4. 运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\build'; python -m esptool --chip esp32c5 -p '\\.\COM17' -b 115200 --before no_reset --after hard_reset --no-stub write_flash '@flash_args'"
```

5. 成功后拔掉 USB，再正常插入，不按 BOOT。

不要按 PWR 代替 RESET。截图：

```text
A_02_CSI烧录成功.png
```

## 5. 设置手机热点和测试环境

【前置条件】固件已烧录。  
【等待他人】不需要。  
【完成后交给】环境记录交小乙，照片交小丁。

热点设置：

```text
频段：2.4 GHz 或最大兼容性
自动关闭：关闭
SSID 和密码：固定，不写入 Git 和截图
```

摆放：

```text
手机热点 <---- 1.5 至 3 米 ----> ESP32-C5
```

手机、C5、桌子和 USB 线在训练期间不能移动。创建：

```text
E:\iot\testdata\raw\CSI测试环境记录.md
```

填写：

```text
日期：
房间：
热点手机：
热点频段：
手机位置：
C5 位置：
两者距离：
人体测试位置：
门窗、风扇、空调状态：
固件 Git commit：
```

拍摄 `A_03_CSI测试环境全景.jpg`。

## 6. 打开官方 CSI 工具

【前置条件】热点和设备位置固定。  
【等待他人】不需要。

首次安装依赖：

```powershell
& 'C:\Users\HP\.espressif\python_env\idf5.5_py3.13_env\Scripts\python.exe' -m pip install -r 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools\requirements.txt'
```

启动：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test\tools'; python esp_csi_tool.py -p COM17"
```

输入热点 SSID、密码，点击 `connect`。按钮变成 `disconnect` 且曲线持续更新才算成功。截图 `A_04_CSI工具连接成功.png`。

## 7. 完成三状态训练

【前置条件】官方工具已连接并持续出数据。  
【等待他人】不需要，这是当前第一优先级。  
【完成后交给】日志先交小乙。

### 7.1 空场

1. delay 设为 10 秒，duration 第一轮设为 30 秒。
2. `add` 不勾选，点击 start。
3. 10 秒内离开测试区。
4. 训练期间不碰设备。
5. 完成后保持无人 60 秒。
6. 记录 `someone`、`move` 误报次数。
7. 截图 `A_05_空场训练验证.png`。

### 7.2 有人活动

1. 人进入固定位置。
2. 正常走动、挥手、转身 60 秒。
3. 记录 `someone_status`、`move_status`、反应延迟和漏报。
4. 截图 `A_06_有人活动验证.png`。

1. 先活动 10 秒。
2. 坐下保持静止 60 秒，正常呼吸。
3. 记录是否从 move 变成 static/still。
4. 一直显示 move 时如实记录。
5. 截图 `A_07_有人静止验证.png`。

三种场景各做 3 轮。一次只修改一个参数。静止误报严重时按顺序尝试：空场训练 60 秒、move sensitivity 0.20 调为 0.10、再调 0.05、filter outliers 5/2 调为 5/4。每次修改后重做三场景。


### 7.3 有人静止
## 8. 保存三份真实日志

【前置条件】至少完成一轮三状态测试。  
【等待他人】不需要。  
【完成后交给】必须先交小乙；副本交小丙和小丁。

```powershell
New-Item -ItemType Directory -Force 'E:\iot\testdata\raw' | Out-Null
```

关闭官方工具。空场日志：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test'; idf.py -p COM17 monitor | Tee-Object -FilePath 'E:\iot\testdata\raw\csi_empty.log'"
```

保持无人 60 秒，按 `Ctrl+]` 退出。用相同命令分别改文件名为 `csi_active.log`、`csi_still.log`，完成活动 60 秒和先活动 10 秒再静止 60 秒。

检查：

```powershell
Get-Item 'E:\iot\testdata\raw\csi_empty.log'
Get-Item 'E:\iot\testdata\raw\csi_active.log'
Get-Item 'E:\iot\testdata\raw\csi_still.log'
```

【交付给小乙】

```text
三份日志
测试环境记录
训练参数
三状态截图
Git commit
已知误报
```

通知小乙：“请分析字段范围，生成 threshold_report.md，并把复测建议交回小甲和小丙。”

## 9. 启动真实 CSI bridge

【前置条件】日志已保存。  
【等待他人】本地运行不等待；接 MQTT 前等待小丙回复“离线 MQTT/HA 已通过”。  
【完成后交给】把实时 `dashboard_state.json` 的局域网 HTTP 地址交小丙，不要用微信反复发送静态文件。

关闭所有 COM17 工具：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17 --baud 115200"
```

应持续显示 `RADAR_DADA -> ...`，并写入：

这里的 `RADAR_DADA` 是乐鑫 `esp-radar` Wi-Fi CSI 示例工程自身的串口标签，不代表已经连接 LD2410D。当前真实数据源仍然只有 ESP32-C5 Wi-Fi CSI。

```text
E:\iot\tools\local_dashboard\static\dashboard_state.json
```

检查：

```powershell
Get-Content 'E:\iot\tools\local_dashboard\static\dashboard_state.json'
```

必须是 `source=csi_bridge`；雷达相关字段为 `null`。

### 9.1 在小甲电脑开放实时 JSON

保持 CSI bridge 窗口运行，再开一个 PowerShell：

```powershell
cd E:\iot\tools\local_dashboard
python server.py --host 0.0.0.0 --port 8088
```

【这一步在干什么】把小甲电脑持续更新的 `dashboard_state.json` 通过 HTTP 提供给小丙电脑读取。四个人使用不同电脑，小丙不能直接访问小甲的 `E:\iot` 本地路径。

以管理员身份打开 PowerShell，放行 8088：

```powershell
New-NetFirewallRule -DisplayName 'Yindun CSI HTTP 8088' -Direction Inbound -Protocol TCP -LocalPort 8088 -Action Allow
```

运行 `ipconfig`，找到小甲当前联网网卡的 IPv4，例如 `192.168.1.20`。先在小甲自己浏览器检查：

```text
http://127.0.0.1:8088/dashboard_state.json
```

然后把以下地址交给小丙：

```text
http://192.168.1.20:8088/dashboard_state.json
```

把示例 IP 换成小甲真实 IP。不要把 `127.0.0.1` 交给小丙。

## 10. 接收小乙报告后复测

【前置条件】小乙交付 `threshold_report.md`。  
【等待他人】需要等待小乙；等待期间第 9 节可正常进行。  
【完成后交给】复测结果交小乙、小丙、小丁。

按小乙建议一次只改一个参数，重新完成三状态各 3 轮。创建：

```text
E:\iot\testdata\raw\CSI参数复测结果.md
```

写明修改前后参数、误报/漏报变化、最终演示参数和适用环境。

## 11. 与小丙真实联调

【前置条件】小丙回复“MQTT、HA、回放均已通过”。  
【需要同时在线】小甲、小丙。  
【完成后交给】联调截图和视频交小丁。

1. 小丙先停止 `replay.py`。
2. 你运行 CSI bridge，独占 COM17。
3. 你运行 `server.py --host 0.0.0.0 --port 8088`，把实时 JSON 地址发给小丙。
4. 小丙先从自己的电脑用浏览器或 `Invoke-RestMethod` 打开 JSON 地址。
5. 小丙运行带 `--csi-url` 参数的 `bridge_final.py`。
6. 测试无人、活动、静止、离开。
7. 检查 HA 使用真实 CSI，雷达显示未接入，距离为空。
8. 拔掉 C5，确认 3 秒内显示离线/降级，而不是永久保留旧状态。

截图：

```text
A_08_真实CSI到MQTT.png
A_09_真实CSI到HA.png
```

## 12. 完成标准

```text
[ ] 固件可编译、烧录和恢复
[ ] 三状态各完成 3 轮
[ ] 三份日志已交小乙
[ ] bridge.py 输出真实 JSON
[ ] 小丙电脑能访问小甲的 `http://<小甲IP>:8088/dashboard_state.json`
[ ] 雷达字段为 false/null
[ ] 已接收小乙报告并完成复测
[ ] 小丙已显示真实 CSI
[ ] C5 断开能显示离线
[ ] 截图、日志、commit 已交小丁
```
