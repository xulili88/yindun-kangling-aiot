# 隐盾·康灵

基于 ESP32-C5 Wi-Fi CSI 的非接触式居家老人监护系统，面向 2026 年全国大学生物联网设计竞赛乐鑫科技赛道。

## 项目主线

```text
ESP32-C5 Wi-Fi CSI / 乐鑫 esp-radar 主感知
-> LD2410D 毫米波雷达辅助校验
-> 本地融合与异常候选状态机
-> MQTT / Home Assistant / 本地仪表盘
-> 火山引擎豆包大模型报警、摘要和久坐提醒
-> 家属手机通知
```

固定原则：

- ESP32-C5 是核心主控。
- Wi-Fi CSI 是主感知链路。
- LD2410D 是可选辅助校验链路，未接入时 CSI 仍独立运行。
- 跌倒输出为“疑似跌倒候选”，不是医疗诊断。
- 呼吸相关能力只做微动趋势定性监测。
- 大模型负责解释、摘要和通知，不直接判断原始传感器。

## 当前进度

| 阶段 | 状态 |
|---|---|
| L1 ESP-IDF 与开发板验证 | 已完成 |
| L2 Wi-Fi CSI / esp-radar 最小验证 | 已完成 |
| L3 CSI 数据进入本地仪表盘 | 大部分完成 |
| L4 LD2410D 辅助链路 | 待完成 |
| L5 MQTT / Home Assistant | 待开始 |
| L6 融合与监护事件 | 待开始 |
| L7 豆包大模型与手机通知 | 待开始 |
| L8 全系统联调 | 待开始 |
| L9 报告、PPT、视频 | 持续记录 |

## 核心文档

- `docs/PROJECT_MASTER_PLAN.md`：项目目标、四人分工、路线图和最终集成方案。
- `docs/INTERFACE_CONTRACT_V1.md`：CSI、雷达、融合、MQTT 和大模型统一接口。
- `docs/PROJECT_PROGRESS_AND_DECISIONS.md`：进度、技术决策、风险和测试记录模板。
- `docs/L2_CSI_STAGE_SUMMARY_AND_REPRODUCTION.md`：L2 完成记录和复现步骤。
- `docs/L3_CSI_TO_LOCAL_DASHBOARD_STEPS.md`：L3 当前桥接操作步骤。

旧版 `项目说明.docx`、`分工.docx` 和相关文档作为历史需求来源保留；若与当前方案冲突，以 `PROJECT_MASTER_PLAN.md` 为准。

## 当前运行入口

CSI 主工程：

```text
E:\iot\esp_projects\esp-csi\examples\esp-radar\console_test
```

CSI 串口桥：

```text
E:\iot\tools\csi_bridge\bridge.py
```

本地仪表盘：

```text
E:\iot\tools\local_dashboard
```

启动仪表盘：

```powershell
cd E:\iot\tools\local_dashboard
python server.py
```

启动真实 CSI 桥接：

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -Command "& 'D:\esp\esp-idf-v5.5.2\export.ps1'; cd 'E:\iot\tools\csi_bridge'; python bridge.py --port COM17"
```

浏览器打开：

```text
http://127.0.0.1:8088
```

注意：COM17 不能同时被 ESP_CSI_TOOL、`idf.py monitor`、XCOM 和 CSI 桥接程序占用。

## 当前硬件

- ESP-SensairShuttle，主控为 ESP32-C5-WROOM-1-N16R8。
- HLK-LD2410D 毫米波雷达。
- USB-TTL、面包板、电阻和转接线。
- 手机热点暂时代替固定路由器。

## 安全与仓库约束

禁止提交：

- Wi-Fi 密码。
- API Key、Token、SendKey。
- `.env`、`secrets/` 中的真实配置。
- ESP-IDF `build/` 产物。
- Word 临时锁文件。
