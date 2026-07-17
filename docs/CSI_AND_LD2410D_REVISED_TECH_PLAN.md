# Wi-Fi CSI 与 LD2410D 的角色修正版

## 一、核心结论

本项目最终技术路线应调整为：

```text
ESP32-C5 Wi-Fi CSI / esp-radar 作为主感知链路
LD2410D 毫米波雷达作为辅助校验链路
MQTT / Home Assistant 作为状态展示与自动化链路
云端大模型作为事件摘要和家属提醒链路
```

不要把 LD2410D 写成“跌倒检测传感器”。更准确的表述是：

```text
LD2410D 用于人体存在、运动/静止、距离/能量变化等辅助判断。
疑似跌倒只能由状态规则推断，不能作为医疗级跌倒检测。
```

## 二、LD2410D 能做什么，不能做什么

### 能做

LD2410D 可以作为毫米波存在传感器，用于：

- 人体是否存在。
- 运动目标 / 静止目标 / 微动目标的状态输出。
- 目标距离或能量数据，具体取决于 UART 协议解析粒度。
- 作为 Wi-Fi CSI 判断结果的校验来源。

### 不能直接做

LD2410D 不能直接、可靠地输出：

- “摔倒”这个语义事件。
- 人体姿态。
- 医疗级呼吸频率。
- 精准健康诊断。

所以项目中应写：

```text
疑似跌倒 / 异常静止 / 夜间异常活动提醒
```

不要写：

```text
精准跌倒检测 / 医疗级跌倒识别
```

## 三、Wi-Fi CSI / esp-radar 应该承担什么

项目说明中写到：

```text
系统利用 ESP32-C5 的 Wi-Fi 信道状态信息感知能力，基于乐鑫官方 esp-radar 开源组件，实现室内人体存在检测、运动强度识别和呼吸微动的定性监测。
```

这句话方向是对的，但建议把“呼吸微动”表述收敛为：

```text
静息微动趋势 / 疑似呼吸微动的定性观察
```

不要承诺：

```text
准确呼吸率检测
```

## 四、融合逻辑建议

最终状态不要只依赖单一传感器，而是使用融合状态：

```text
csi_presence
csi_motion_level
csi_micro_motion_score
radar_presence
radar_motion
radar_distance
fused_presence
fused_event
```

### 基础融合规则

```text
如果 CSI 检测到活动，且雷达检测到有人：
    fused_presence = ON
    fused_event = active

如果 CSI 较稳定，但雷达检测到有人且静止：
    fused_presence = ON
    fused_event = still

如果 CSI 波动明显，但雷达无人：
    可能是风扇、宠物、门窗、路由器干扰
    fused_event = uncertain

如果雷达有人且长时间静止：
    fused_event = long_still

如果先出现较强运动，随后长时间静止：
    fused_event = abnormal_candidate
```

## 五、是否满足乐鑫命题要求

如果最终实现为：

```text
ESP32-C5 运行 Wi-Fi CSI / esp-radar
LD2410D 作为辅助传感器
ESP32-C5 通过 MQTT 上报
Home Assistant 展示和自动化
云端大模型生成提醒摘要
```

则方向满足乐鑫 AIoT 命题要求。

如果最终只有：

```text
LD2410D Type-C -> 电脑仪表盘
```

则不建议作为最终参赛方案，因为 ESP32-C5 没有成为主控，也没有体现乐鑫 CSI / AIoT 生态。

## 六、修改后的开发流程

### L1：保留已完成内容

- ESP-IDF v5.5.2 环境。
- ESP32-C5 hello_world 编译烧录。
- LD2410D 单独 Type-C 输出测试。
- 本地仪表盘。

### L2：先做 LD2410D 临时桥接

目的：让软件展示不断线。

```text
LD2410D 底板 Type-C
-> 电脑串口
-> Python bridge
-> 本地仪表盘
```

定位：

```text
临时联调，不作为最终方案。
```

### L3：新增 CSI 最小验证

目标：证明 ESP32-C5 能采集 CSI 或运行 esp-radar / esp_wifi_sensing 示例。

推荐顺序：

1. 下载或创建 `esp-radar` / `esp_wifi_sensing` 示例工程。
2. target 设置为 `esp32c5`。
3. 使用 ESP-IDF v5.5.2 编译。
4. 先跑 console / WebSerial / 日志输出，不急着接 MQTT。
5. 做空房间训练。
6. 记录有人进入、走动、静止时的状态变化或曲线截图。

交付：

- CSI 原始数据或诊断数据截图。
- active / inactive 状态变化截图。
- 训练过程记录。

### L4：补齐 ESP32-C5 读取 LD2410D

目标：让 LD2410D 从临时 Type-C 桥接回到 ESP32-C5。

需要：

```text
焊底板排针，或借实验室焊接工具。
```

接线：

```text
LD2410D UART_Tx -> 1K -> ESP CN4 GPIO4
LD2410D GND     -> ESP GND
LD2410D VCC     -> 5V
```

交付：

- ESP monitor 输出 LD2410D 原始 HEX。
- ESP 解析 presence / motion。

### L5：ESP32-C5 融合判断

目标：

```text
CSI 状态 + 雷达状态 -> fused_event
```

先做简单规则，不做复杂模型：

```text
active
still
empty
uncertain
long_still
abnormal_candidate
```

### L6：MQTT / HA / 大模型

ESP32-C5 上报：

```text
home/yindun/csi_presence
home/yindun/csi_motion
home/yindun/radar_presence
home/yindun/fused_event
```

Home Assistant 展示：

- 当前是否有人。
- 当前活动强度。
- 雷达校验结果。
- 疑似异常事件。

大模型只做：

```text
事件摘要、家属提醒、自然语言解释。
```

不要让大模型直接做医疗判断。

## 七、项目说明建议改写

推荐表述：

```text
系统以 ESP32-C5 为核心，利用 Wi-Fi CSI 信道状态信息和乐鑫 esp-radar / esp_wifi_sensing 组件实现室内人体存在与运动状态感知；同时融合 LD2410D 毫米波雷达的人体存在和静止/运动状态，用于校验 Wi-Fi CSI 在风扇、门窗、宠物等干扰场景下的误触发。系统通过 MQTT 接入 Home Assistant，并调用云端大模型将异常事件整理为家属可读提醒。
```

风险收敛表述：

```text
本系统不直接提供医疗级跌倒诊断，只输出疑似异常静止、夜间异常活动等提醒，由家属进一步确认。
```
