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

## 接线原则

- LD2410D VCC 接 5V，GND 接 GND。
- LD2410D TX 接 ESP32-C5 UART RX。
- LD2410D RX 第一阶段可不接。
- 若雷达 TX 空闲电压接近 5V，用 1K + 2K 分压到约 3.3V。
- 若雷达 TX 本身为 3.3V，不要分压过度，可只串 1K 做保护。

## 待确认

- ESP-SensairShuttle 实际外置引脚编号。
- 哪个 GPIO 最适合做 UART RX。
- 板子插入电脑后枚举出的真实 COM 口。

