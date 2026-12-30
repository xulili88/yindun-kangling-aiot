# 项目路线图

本路线图是 `PROJECT_MASTER_PLAN.md` 的阶段摘要。

## L1：环境与开发板验证

状态：已完成。

- ESP-IDF v5.5.2。
- ESP32-C5 编译、烧录和串口验证。
- 当前开发板端口 COM17。

## L2：Wi-Fi CSI / esp-radar 最小验证

状态：已完成。

- 乐鑫官方 `esp-csi` 仓库。
- `esp-radar/console_test`。
- 手机热点连接。
- `CSI_DATA`、`RADAR_DADA` 和官方可视化工具。
- 有人和运动状态初步验证。

继续优化：三状态训练、阈值和静止误报。

## L3：真实 CSI 接入本地仪表盘

状态：大部分完成。

- CSI 串口桥已完成。
- 仪表盘已读取真实 CSI。
- 参数已改为 CSI 波形抖动、活动强度和状态持续。
- 已预留雷达字段。

剩余：统一协议 v1、回放工具和标准数据集。

## L4：LD2410D 辅助校验

状态：待完成。

执行顺序：

1. 独立 UART/Type-C 原始数据测试。
2. 按用户手册解析存在、运动和距离等可用字段。
3. 输出统一雷达状态。
4. 先通过电脑桥接联调融合。
5. 最终通过 UART 接入 ESP32-C5。

## L5：MQTT / Home Assistant

状态：待开始。

- Mosquitto Broker。
- ESP32-C5 或桥接程序发布统一 MQTT 消息。
- HA 仪表盘、历史记录和自动化。
- 网络断开和自动重连测试。

## L6：融合与居家监护事件

状态：待开始。

事件：

```text
empty
active
still
uncertain
long_still
sedentary_candidate
fall_candidate
```

要求：时间窗口、防抖、原因码、雷达缺失降级。

## L7：豆包大模型与手机通知

状态：待开始。

- 疑似跌倒报警。
- 久坐提醒。
- 每日简单健康状态总结。
- 手机通知。
- 云端失败时固定模板降级。

## L8：全系统联调

```text
真实 CSI
-> 雷达辅助校验
-> 融合事件
-> MQTT / Home Assistant
-> 豆包大模型
-> 手机通知
```

## L9：参赛材料

- 技术报告。
- PPT。
- 1 到 5 分钟演示视频。
- GitHub 项目说明和代码。
- 测试记录、截图和答辩问题清单。

详细任务、成员分工和验收要求见 `PROJECT_MASTER_PLAN.md`。
