# 隐盾·康灵 AIoT 居家异常监护系统

基于乐鑫 ESP-SensairShuttle（ESP32-C5）与 HLK-LD2410D 毫米波雷达的非接触式居家老人异常监护原型。项目面向 2026 年全国大学生物联网设计竞赛乐鑫赛道，优先完成稳定可演示闭环，再逐步加入 Wi-Fi CSI、大模型摘要和语音交互等加分项。

## 当前硬件

- ESP-SensairShuttle，主控模组：ESP32-C5-WROOM-1-N16R8
- HLK-LD2410D 毫米波雷达
- 杜邦线
- 1K、2K、1/4W 电阻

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
| L2 烧录验证 | 识别开发板 COM 口，烧录 hello_world | 待插板 |
| L3 雷达读取 | LD2410D 原始 UART 数据读取 | 待开始 |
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
├── 第一阶段_环境搭建记录.md
├── 隐盾康灵_完整操作文档_调整版.docx
├── 项目说明.docx
├── 分工.docx
└── 乐鑫命题和开发板类型情况说明(1).pdf
```

## 近期执行顺序

1. 插上 ESP-SensairShuttle，确认新增非蓝牙 COM 口。
2. 烧录并监控 hello_world。
3. 用 USB-TTL 或 ESP32-C5 读取 LD2410D 原始 UART 数据。
4. 写最小雷达解析程序，先输出 presence/motion。
5. 接 MQTTX/Mosquitto，完成 `home/yindun/#` 主题上报。

