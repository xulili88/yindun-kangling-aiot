# 项目路线图

## 第 1 阶段：环境和开发板验证

目标：证明 ESP32-C5 开发环境可用，开发板能烧录和串口监控。

验收标准：

- `idf.py build` 成功。
- 电脑识别 ESP-SensairShuttle 的真实 COM 口。
- `idf.py -p COMx flash monitor` 能看到 hello_world 输出。

当前进展：

- ESP-IDF v5.5.2 已安装。
- `hello_world_c5` 已针对 `esp32c5` 编译成功。
- 已通过 COM17 烧录并运行 hello_world。

## 第 2 阶段：LD2410D 原始数据读取

目标：不要先写复杂解析，先确认雷达硬件、电平、波特率、串口接线都可靠。

验收标准：

- USB-TTL 或 ESP32-C5 能读到 LD2410D 原始字节。
- 人靠近、离开、静止时数据有变化。
- 记录雷达供电、电平和实际接线图。

当前进展：

- `esp_projects/radar_uart_test` 已创建。
- 默认配置：UART1，RX GPIO4，波特率 256000。
- 工程已针对 ESP32-C5 编译成功。

## 第 3 阶段：最小状态解析

目标：把雷达数据转成比赛演示能用的状态。

输出主题建议：

- `home/yindun/presence`: `ON` / `OFF`
- `home/yindun/motion`: `none` / `still` / `active`
- `home/yindun/event`: `normal` / `long_still` / `night_active` / `suspected_fall`

## 第 4 阶段：MQTT 和本地联动

目标：形成可演示闭环。

验收标准：

- MQTTX/MQTT Explorer 能订阅 `home/yindun/#`。
- Home Assistant 或替代仪表盘能显示实时状态。
- LED、蜂鸣器或继电器能响应事件。

## 第 5 阶段：大模型和手机通知

目标：满足赛题“云端大模型”要求，同时保持报警稳定。

原则：

- 本地规则负责判断事件。
- 大模型只负责生成简洁提醒文本。
- 大模型失败时退回固定模板。

## 第 6 阶段：加分项

优先级：

1. Wi-Fi CSI motion score 曲线。
2. ESP-SensairShuttle 语音控制。
3. 板载 BME690、BMI270/BMM350 数据扩展。

加分项不能影响 L1-L5 演示稳定性。
