# 隐盾·康灵 AIoT 居家异常监护系统

基于乐鑫 ESP-SensairShuttle（ESP32-C5）与 HLK-LD2410D 毫米波雷达的非接触式居家老人异常监护原型。项目面向 2026 年全国大学生物联网设计竞赛乐鑫赛道，优先完成稳定可演示闭环，再逐步加入 Wi-Fi CSI、大模型摘要和语音交互等加分项。

## 当前硬件

- ESP-SensairShuttle，主控模组：ESP32-C5-WROOM-1-N16R8
- HLK-LD2410D 毫米波雷达
- 杜邦线
- 1K、2K、1/4W 电阻

## 关键采购确认

- ESP-SensairShuttle 外接 GPIO 4Pin 口：官方原理图标注为 `HC-1.0-4PWT`，买 `1.0mm 间距 4Pin 转杜邦线`。
- LD2410D 雷达端小插座：与 ESP 板子接口不是同一个规格，按雷达模块卖家/实测规格另买对应转杜邦线。
- 第一阶段 LD2410D 不从 ESP 外接 GPIO 口取电；雷达 VCC 用 5V 供电，ESP 与雷达共地，雷达 TX 通过 1K 电阻接 ESP GPIO4。

## 技术路线

1. LD2410D 通过 UART 输出人体存在/运动状态。
2. ESP32-C5 读取雷达数据，完成基础状态机和异常事件判断。
3. ESP32-C5 通过 Wi-Fi/MQTT 上报状态。
4. Home Assistant 或电脑端仪表盘展示状态并触发自动化。
5. 云端大模型把异常事件整理成家属可读提醒。
6. Wi-Fi CSI、语音控制、板载传感器作为加分项逐步接入。

## 阶段优先级

| 阶段 | 目标 | 状态 |
|---|---|---|
| L1 环境搭建 | ESP-IDF v5.5.2 + ESP32-C5 hello_world 编译 | 已完成 |
| L2 烧录验证 | 识别开发板 COM 口，烧录 hello_world | 已完成，COM17 |
| L3 雷达读取 | LD2410D 原始 UART 数据读取 | 测试工程已创建，待接线烧录 |
| L4 MQTT 闭环 | ESP32-C5 上报 MQTT，电脑端订阅 | 待开始 |
| L5 本地联动 | 仪表盘、灯/蜂鸣器、异常规则 | 待开始 |
| L6 云端摘要 | 手机推送 + 大模型摘要 | 待开始 |
| L7 加分项 | Wi-Fi CSI 曲线、语音控制、板载传感器 | 可选 |

## 本地开发环境

当前主机已配置：

- ESP-IDF：`D:\esp\esp-idf-v5.5.2`
- ESP-IDF Tools：`C:\Users\HP\.espressif`
- 示例工程：`E:\iot\esp_projects\hello_world_c5`

打开 ESP-IDF 终端：

```powershell
E:\iot\esp_idf_shell.ps1
```

编译：

```powershell
idf.py build
```

插上开发板并确认 COM 口后烧录：

```powershell
idf.py -p COMx flash monitor
```

## 仓库结构

```text
.
├── docs/                         # 项目规划、协作流程、硬件记录
├── esp_projects/hello_world_c5/   # ESP-IDF hello_world 验证工程
├── esp_projects/radar_uart_test/  # LD2410D UART 原始数据打印工程
├── 第一阶段_环境搭建记录.md
├── 隐盾康灵_完整操作文档_调整版.docx
├── 项目说明.docx
├── 分工.docx
└── 乐鑫命题和开发板类型情况说明(1).pdf
```

## 近期执行顺序

1. 购买 ESP-SensairShuttle 外接 GPIO 用的 `1.0mm 间距 4Pin 转杜邦线`。
2. 接线：LD2410D VCC -> 5V，GND -> GND 共地，TX -> 1K 电阻 -> ESP CN4 GPIO4。
3. 烧录 `esp_projects/radar_uart_test`。
4. 查看串口中是否出现 `RX xx bytes` 和十六进制数据。
5. 数据稳定后再写最小雷达解析程序，输出 presence/motion。
