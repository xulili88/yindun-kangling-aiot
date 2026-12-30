# L3：把 CSI 状态接入本地仪表盘

> 更新说明（2026-07-18）：当前仪表盘已恢复最初三栏布局，并修正为真实 CSI 参数。后续统一接口以 `docs/INTERFACE_CONTRACT_V1.md` 为准，项目总路线以 `docs/PROJECT_MASTER_PLAN.md` 为准。

## 1. 是否必须先训练三种状态

不必须。

L3 的目标是先完成：

```text
ESP32-C5 输出 CSI / RADAR_DADA
-> 电脑端串口桥接脚本解析状态
-> 本地仪表盘显示 presence / motion / csi_state / motion_level
```

所以即使暂时没有完成空场训练、有人静止、有人运动三种状态的稳定标定，也可以先接仪表盘。

训练的作用是让状态更准；仪表盘接入的作用是让数据链路先跑通。这两个任务可以分开做。

建议顺序：

```text
今天：先接仪表盘，完成 L3 最小闭环截图
明天：重新 Train，优化 none / someone / static / move 的稳定性
```

## 2. 是否可以用之前写的仪表盘

可以。

之前的仪表盘目录是：

```text
E:\iot\tools\local_dashboard
```

它原来主要用于模拟数据和 LD2410D 雷达桥接。现在已经新增了 CSI 桥接脚本：

```text
E:\iot\tools\csi_bridge\bridge.py
```

这个脚本会读取 ESP32-C5 串口输出中的 `RADAR_DADA` 行，并写入仪表盘读取的 JSON 文件：

```text
E:\iot\tools\local_dashboard\static\dashboard_state.json
```

仪表盘当前主要显示：

```text
人体存在 = 有人 / 无人
运动状态 = 活动中 / 静止 / 无活动
CSI 活动等级 = 低 / 中 / 高
CSI 波形抖动 = waveform_jitter
CSI 活动强度 = 项目派生的 0-100 相对分数
当前状态持续 = 页面本地计时
```

参数注意事项：

- `CSI 波形抖动` 来自乐鑫 `RADAR_DADA` 中的 `waveform_jitter`，表示当前信道波形变化程度，没有米或百分比单位。
- `CSI 活动强度` 是桥接程序根据波形特征和状态换算的相对分数，不是人体存在概率，也不是准确率。
- `当前状态持续` 是页面计时，状态切换后重新开始。
- 当前 CSI 主线不能直接输出人体距离。只有 LD2410D 后续接入并提供有效距离时，才能显示雷达距离。

当前项目方案以 Wi-Fi CSI 为主感知链路，LD2410D 毫米波雷达后续作为辅助校验链路。因此 L3 的状态 JSON 已经预留融合字段：

```text
csi_presence       CSI 原始人体存在判断
csi_motion         CSI 原始运动判断
radar_presence     LD2410D 人体存在判断，当前未接入时为 null
radar_motion       LD2410D 运动判断，当前未接入时为 null
radar_distance_m   LD2410D 距离，当前未接入时为 null
fused_presence     融合后人体存在状态
fused_motion       融合后运动状态
fused_event        融合事件，例如 active / still / empty / csi_motion_unconfirmed
```

如果未训练好时出现 `csi_presence=false` 但 `csi_motion=true`，桥接脚本会把它标记为：

```text
fused_event = csi_motion_unconfirmed
```

这表示“CSI 检测到运动扰动，但人体存在状态尚未被确认”。后续接入 LD2410D 后，这类状态就可以交给雷达辅助确认，用于过滤风吹窗帘、宠物走动等非人体干扰。

## 3. 重要限制：COM17 不能同时被多个程序占用

以下程序不能同时打开 COM17：

- ESP_CSI_TOOL 可视化工具
- `idf.py monitor`
- XCOM / SSCOM
- VS Code 串口监视器
- `tools/csi_bridge/bridge.py`

做 L3 仪表盘时，需要关闭 ESP_CSI_TOOL，让 `csi_bridge` 独占 COM17。

## 4. L3 操作流程

### 4.1 确认开发板正在正常运行

开发板用 USB-C 插电脑。

不要按 `BOOT`。

不要打开 ESP_CSI_TOOL。

如果刚烧录完，拔掉 USB 后重新插上，让开发板正常启动。

### 4.2 打开本地仪表盘服务器

新开一个 PowerShell 窗口，运行：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

看到：

```text
Local dashboard running at http://127.0.0.1:8088
```

然后浏览器打开：

```text
http://127.0.0.1:8088
```

这个 PowerShell 窗口不要关。

### 4.3 打开 CSI 串口桥接

再新开一个 PowerShell 窗口，运行：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17"
```

正常会看到：

```text
Reading ESP32-C5 CSI radar output from COM17 at 115200 baud
Writing dashboard state to E:\iot\tools\local_dashboard\static\dashboard_state.json
Waiting for RADAR_DADA lines. Press Ctrl+C to stop.
```

当收到数据后，会持续出现：

```text
RADAR_DADA -> csi_state=ACTIVE presence=True motion=True motion_level=medium energy=...
```

或者：

```text
RADAR_DADA -> csi_state=INACTIVE presence=False motion=False motion_level=low energy=...
```

### 4.4 查看仪表盘

回到浏览器中的仪表盘页面。

正常现象：

- 页面底部数据源显示 `真实 CSI 桥接`
- 实时状态会跟随 ESP32-C5 输出变化
- 有人/无人、活动/静止会在界面上变化
- 事件日志会记录状态切换

如果状态不够准，先不用卡住。L3 截图重点是“真实 CSI 数据已经进入仪表盘”。

如果页面底部显示：

```text
真实 CSI 桥接：ACTIVE / csi_motion_unconfirmed / low / 雷达待接入 / ...
```

这是正常的，说明 CSI 主线已经接入，雷达校验接口也已经预留。

## 5. L3 截图清单

建议保存：

```text
L3_01_local_dashboard启动成功.png
L3_02_csi_bridge收到RADAR_DADA.png
L3_03_仪表盘显示真实CSI桥接.png
L3_04_人体运动状态进入仪表盘.png
```

截图重点：

- PowerShell 中 `csi_bridge` 正在输出 `RADAR_DADA -> ...`
- 浏览器仪表盘底部显示 `真实 CSI 桥接`
- 仪表盘状态不是纯模拟数据
- 人体运动时 `motion` 或 `ACTIVE` 有变化

## 6. 常见问题

### 6.1 `Failed to open COM17`

原因：COM17 被占用，或者端口号变了。

处理：

1. 关闭 ESP_CSI_TOOL。
2. 关闭 `idf.py monitor`。
3. 关闭 XCOM / SSCOM。
4. 查看设备管理器确认实际 COM 口。
5. 如果不是 COM17，把命令里的 COM17 改成实际端口。

### 6.2 仪表盘还是模拟数据

看页面底部，如果显示模拟数据，说明 `dashboard_state.json` 里还没有 `source = csi_bridge`。

处理：

1. 确认 `bridge.py` 正在运行。
2. 确认 `bridge.py` 终端有 `RADAR_DADA -> ...` 输出。
3. 刷新浏览器页面。

### 6.3 一直 ACTIVE 或一直 move

这是训练和阈值问题，不是 L3 接入失败。

当前 L3 只要求数据进入仪表盘。明天重新空场训练后，再优化状态准确性。

## 7. L3 阶段文档/PPT表述

可以写：

```text
在 L3 阶段，系统将 ESP32-C5 运行的 esp-radar 示例输出接入电脑端本地仪表盘。通过 Python 串口桥接程序解析串口中的 RADAR_DADA 数据，并转换为 csi_state、presence、motion、motion_level 等统一状态字段，写入本地 JSON 状态文件，由浏览器仪表盘实时读取和展示。该阶段完成了从 Wi-Fi CSI 感知结果到本地可视化看板的最小闭环，为后续接入 MQTT、Home Assistant 和异常提醒逻辑提供了统一数据接口。
```
