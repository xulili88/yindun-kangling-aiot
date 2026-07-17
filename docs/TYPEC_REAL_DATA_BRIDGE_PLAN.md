# Type-C 真实雷达数据临时接入方案

## 这和正常接 ESP 有什么区别

正常最终方案：

```text
LD2410D UART_Tx
-> ESP32-C5 GPIO4
-> ESP32-C5 解析 presence/motion
-> MQTT/HTTP
-> 仪表盘/提醒
```

当前无焊接临时方案：

```text
LD2410D + 底板 Type-C
-> 电脑 COM 口
-> Python 桥接脚本
-> dashboard_state.json
-> 仪表盘/提醒
```

区别：

```text
最终方案由 ESP 读雷达。
临时方案由电脑读雷达。
```

相同点：

```text
雷达本体是真实 LD2410D。
串口数据是真实雷达输出。
仪表盘、事件逻辑、后续 MQTT 数据格式可以保持一致。
```

## 为什么这个方案有价值

它可以在没有排针、没有焊接条件时继续推进：

- 验证 LD2410D 真实输出。
- 验证电脑端可视化。
- 验证事件日志和异常提醒流程。
- 为后续 ESP 接入保留统一 JSON 数据格式。

答辩表述：

```text
当前阶段受限于无焊接转接件，先采用底板 USB-UART 将 LD2410D 真实雷达数据接入上位机。
软件层已按 ESP32-C5 后续上报格式设计，后续仅替换数据入口，不重写仪表盘和业务逻辑。
```

## 运行步骤

### 1. 安装 pyserial

```powershell
python -m pip install pyserial
```

### 2. 接入雷达

```text
LD2410D 插到底板
底板 Type-C 接电脑
关闭 XCOM/SSCOM
确认底板 COM 口，例如 COM18
```

### 3. 启动雷达桥接

```powershell
cd E:\iot\tools\radar_bridge
python bridge.py --port COM18 --baud 256000
```

成功时会看到：

```text
RX 256 bytes -> presence=True motion=True ...
```

### 4. 启动仪表盘

另开一个 PowerShell：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

浏览器打开：

```text
http://127.0.0.1:8088
```

如果页面底部显示：

```text
真实雷达桥接
```

说明仪表盘正在读取 Type-C 雷达桥接数据。

## 后续切回 ESP 的方式

等有排针/焊接条件后：

```text
LD2410D UART_Tx -> 1K -> ESP GPIO4
LD2410D GND -> ESP GND
LD2410D VCC -> 5V
```

然后让 ESP 输出同样的 JSON 字段：

```json
{
  "device_id": "sensair-c5-demo",
  "presence": true,
  "motion": true,
  "distance_m": 1.86,
  "energy": 74,
  "state": "active",
  "event": "motion"
}
```

仪表盘不用推翻，只替换数据来源。
