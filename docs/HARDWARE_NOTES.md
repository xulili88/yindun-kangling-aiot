# 硬件记录

## 开发板

型号：ESP-SensairShuttle

主控模组：ESP32-C5-WROOM-1-N16R8

赛题资料说明：

- 配备 BME690、BMI270 & BMM350 传感器子板。
- 配备 LCD、麦克风、扬声器接口。
- 支持 I2C、RGB 灯带、外置引脚等接口。

## 雷达

型号：HLK-LD2410D

第一阶段目标：

- 先确认供电和 UART 原始数据。
- 再解析 presence/motion。
- 不直接承诺医疗级跌倒检测，只做疑似异常提醒。

单独测试记录：

- 2026-07-13：LD2410D 通过 HLK-LD02-KIT 底板 Type-C 接入电脑，枚举为 `COM18: USB-SERIAL`。
- XCOM 参数：256000 baud, 8 data bits, 1 stop bit, no parity, HEX display。
- 结果：接收窗口持续输出十六进制数据；无人和手靠近时均有持续输出。
- 备注：当前 XCOM 数据肉眼难以直接判断有人/无人状态，后续应使用官方雷达工具或 ESP32-C5 原始帧读取进一步确认协议帧和状态字节。

## 接线原则

- LD2410D VCC 接 5V，GND 接 GND。
- LD2410D TX 接 ESP32-C5 UART RX。
- LD2410D RX 第一阶段可不接。
- 若雷达 TX 空闲电压接近 5V，用 1K + 2K 分压到约 3.3V。
- 若雷达 TX 本身为 3.3V，不要分压过度，可只串 1K 做保护。

## ESP-SensairShuttle 外接 GPIO 接口

官方 External Interface 原理图中，外接 GPIO 4Pin 连接器标号为 `CN4`，型号标注为 `HC-1.0-4PWT`，因此该接口应按 1.0mm 间距采购转接线，不按 1.25mm 采购。

CN4 引脚顺序：

```text
1 -> GPIO5 / EXT_IO2
2 -> GPIO4 / EXT_IO1
3 -> VCC_3V3
4 -> GND
```

第一阶段只建议使用：

```text
ESP CN4 GPIO4 -> 读取 LD2410D UART_Tx
ESP CN4 GND   -> 与雷达供电侧共地
```

注意：CN4 第 3 脚是 `VCC_3V3`，不是 5V。LD2410D 的 VCC 需要 5V，第一阶段不要把雷达 VCC 接到 CN4 的 `VCC_3V3`。

## 待确认

- LD2410D 模块端 5Pin 小插座的实际间距，用卡尺或卖家规格确认后再买对应转杜邦线。
- 板子插入电脑后枚举出的真实 COM 口：COM17。

## 当前雷达测试固件

路径：

```text
E:\iot\esp_projects\radar_uart_test
```

默认接线：

```text
LD2410D VCC -> USB-TTL 5V 或雷达底板 5V 供电
LD2410D GND -> ESP-SensairShuttle GND 和供电侧 GND 共地
LD2410D TX  -> 1K 电阻 -> ESP-SensairShuttle CN4 GPIO4
LD2410D RX  -> 暂不接
```

固件行为：

- 每 0.5 秒读取一次 UART1。
- 有数据时打印 `RX xx bytes` 和十六进制内容。
- 无数据时提示检查 VCC/GND/TX/GPIO4 和波特率。
