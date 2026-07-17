# 雷达底板 Type-C 临时桥接方案

这个方案用于没有排针、没有焊接工具时继续推进项目。

临时架构：

```text
LD2410D + 底板 Type-C
-> 电脑 COM 口
-> Python 桥接脚本
-> dashboard_state.json
-> 本地仪表盘
```

它和最终 ESP 方案的关系：

```text
最终方案：LD2410D -> ESP32-C5 -> MQTT/HTTP -> 仪表盘
临时方案：LD2410D -> 电脑串口 -> Python -> 仪表盘
```

区别只在“谁读取雷达串口”。数据格式保持一致，方便后续替换。

## 安装依赖

只需要安装一次：

```powershell
python -m pip install pyserial
```

## 运行方式

1. LD2410D 插到底板。
2. 底板 Type-C 接电脑。
3. 关闭 XCOM，避免 COM 口被占用。
4. 确认雷达底板 COM 口，例如 `COM18`。
5. 运行：

```powershell
cd E:\iot\tools\radar_bridge
python bridge.py --port COM18 --baud 256000
```

如果能读到数据，会持续显示：

```text
RX xxx bytes -> presence=True motion=True ...
```

## 打开仪表盘

另开一个 PowerShell：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

浏览器打开：

```text
http://127.0.0.1:8088
```

然后点击右上/底部状态，如果页面显示“真实雷达桥接”，说明正在读桥接数据。

## 注意

当前桥接脚本先做“真实串口有数据 -> 状态上报”的最小闭环。LD2410D 协议精确解析后续再补。

这一步的比赛表述：

```text
由于硬件转接件暂缺，当前先用雷达底板 USB-UART 将 LD2410D 真实数据接入上位机仪表盘。
软件层采用统一 JSON 状态格式，后续 ESP32-C5 接入后无需重写仪表盘。
```
