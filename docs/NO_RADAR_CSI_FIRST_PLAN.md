# 不接雷达时的 CSI 优先开发方案

## 一、结论

如果暂时不加入 LD2410D 雷达，项目仍然可以按乐鑫赛道继续推进。

推荐主线改为：

```text
ESP32-C5 / ESP-SensairShuttle
-> Wi-Fi CSI / esp-radar / esp_wifi_sensing
-> 人体存在与运动状态感知
-> MQTT / Home Assistant
-> 云端大模型事件摘要
```

LD2410D 雷达改为：

```text
后期辅助校验项 / 加分项 / 鲁棒性增强项
```

## 二、为什么不接雷达也能成立

乐鑫命题强调的是：

- 使用 ESP32-S3 / ESP32-C5 / ESP32-P4 之一作为核心。
- 体现 AIoT 应用。
- 体现传感器、数据融合或多维感知。
- 对接云端大模型服务。

ESP32-C5 的 Wi-Fi CSI 本身就是无线感知数据源，`esp-radar` / `esp_wifi_sensing` 官方组件也明确面向人体存在和运动检测。

ESP-SensairShuttle 板载还包含：

```text
BME690
BMI270
BMM350
LCD / 麦克风 / 扬声器接口
```

因此，即使暂时不接 LD2410D，也可以通过：

```text
Wi-Fi CSI + 板载传感器 + 大模型
```

构成乐鑫生态下的 AIoT 系统。

## 三、项目说明需要修改的地方

原表述：

```text
融合 LD2410 毫米波雷达进行数据校验。
```

建议改成：

```text
系统首先基于 ESP32-C5 的 Wi-Fi CSI 信道状态信息实现室内人体存在与运动状态感知；后续可融合 LD2410D 毫米波雷达作为辅助校验，提高在风扇、门窗、宠物移动等干扰场景下的鲁棒性。
```

不要把雷达写成第一阶段必须项。

## 四、现在开发流程怎么改

### L1：保留已完成内容

- ESP-IDF v5.5.2 环境。
- ESP32-C5 hello_world 烧录。
- 本地仪表盘。
- LD2410D Type-C 单独测试，作为备选证据。

### L2：立即转向 CSI 最小验证

目标：

```text
ESP32-C5 能运行 esp-radar / esp_wifi_sensing 示例，并输出 ACTIVE / INACTIVE 或诊断数据。
```

任务：

1. 创建 `esp-radar` 示例工程。
2. target 设置为 `esp32c5`。
3. 编译、烧录、打开 monitor。
4. 连接稳定 Wi-Fi 路由器。
5. 进行空房间训练/标定。
6. 测试无人、有人走动、有人静止三种状态。
7. 保存日志、截图和视频。

### L3：把 CSI 状态接入仪表盘

目标：

```text
ESP32-C5 输出 CSI 感知状态
-> 串口 / MQTT
-> 本地仪表盘
```

先不急着接 Home Assistant，先让电脑端能看到：

```text
csi_state = ACTIVE / INACTIVE
presence = ON / OFF
motion_level = low / medium / high
```

### L4：MQTT / Home Assistant

主题建议：

```text
home/yindun/csi/state
home/yindun/csi/presence
home/yindun/csi/motion
home/yindun/event
```

### L5：大模型摘要

大模型输入事件，不直接做传感器判断：

```json
{
  "source": "wifi_csi",
  "event": "long_still",
  "presence": true,
  "motion": "still",
  "duration": 60
}
```

### L6：雷达后接入

等有焊接条件后再做：

```text
LD2410D -> ESP32-C5 GPIO4
```

它的角色是：

```text
校验 CSI 判断
降低误报
作为多传感器融合加分
```

## 五、是否需要买新硬件

最小验证不需要额外购买雷达相关硬件。

建议已有：

```text
ESP-SensairShuttle
电脑
USB-C 数据线
稳定 Wi-Fi 路由器或热点
```

更稳的比赛测试环境建议：

```text
单独 2.4G Wi-Fi 路由器
或可稳定开热点的手机/电脑
```

暂时不需要买：

```text
新的毫米波雷达
排针
焊接工具
显示屏
```

如果后续要把雷达作为融合项，再补：

```text
2.54mm 排针
焊接工具
或找实验室帮焊
```

## 六、推荐项目定位

最终答辩推荐说法：

```text
本项目以 ESP32-C5 为核心，优先基于 Wi-Fi CSI 和乐鑫 esp-radar / esp_wifi_sensing 组件实现非接触式人体存在与运动状态感知；系统通过 MQTT 接入 Home Assistant，并调用云端大模型将异常事件整理为家属可读提醒。LD2410D 毫米波雷达作为后续辅助校验模块，用于提升复杂环境下的可靠性。
```
