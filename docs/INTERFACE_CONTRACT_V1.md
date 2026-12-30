# 隐盾·康灵统一接口协议 v1

版本：1.0  
状态：开发基线  
所有者：全体成员共同维护，小甲负责最终固件实现，小丙负责 MQTT/HA 消费端

## 1. 设计目标

统一接口用于保证以下模块可以独立开发并最终合并：

```text
ESP32-C5 CSI 固件
LD2410D 解析器
融合规则
串口桥接
MQTT
Home Assistant
本地仪表盘
豆包大模型服务
```

接口原则：

- Wi-Fi CSI 是主感知源。
- 雷达是可选辅助源。
- 雷达缺失不能阻止状态输出。
- 缺失数值用 `null`，不能用 0 冒充真实测量。
- 原始字段和派生字段必须区分。
- 大模型只接收事件和摘要，不直接接收高频原始 CSI。

## 2. MQTT 主题

设备 ID 示例：`esp32c5-csi-demo`

```text
yindun/v1/<device_id>/telemetry
yindun/v1/<device_id>/state
yindun/v1/<device_id>/event
yindun/v1/<device_id>/status
yindun/v1/<device_id>/cmd
```

| 主题 | 用途 | QoS | Retain |
|---|---|---:|---:|
| `telemetry` | 高频传感器和特征数据 | 0 | false |
| `state` | 当前标准状态 | 1 | true |
| `event` | 状态切换、久坐、异常候选 | 1 | false |
| `status` | online/offline、固件版本和连接状态 | 1 | true |
| `cmd` | 白名单下行命令 | 1 | false |

## 3. 完整遥测消息

```json
{
  "schema_version": "1.0",
  "device_id": "esp32c5-csi-demo",
  "seq": 1024,
  "timestamp_ms": 1784370000000,
  "uptime_ms": 88000,
  "csi": {
    "available": true,
    "trained": true,
    "presence": true,
    "motion": true,
    "motion_level": "medium",
    "waveform_wander": 0.012345,
    "wander_average": 0.010200,
    "someone_threshold": 0.009000,
    "waveform_jitter": 0.003581,
    "jitter_median": 0.002900,
    "move_threshold": 0.004200,
    "activity_score": 28,
    "micro_motion_level": "unknown"
  },
  "radar": {
    "available": false,
    "presence": null,
    "motion": null,
    "distance_m": null,
    "moving_energy": null,
    "stationary_energy": null
  },
  "fusion": {
    "presence": true,
    "motion": "active",
    "event": "active",
    "mode": "csi_only",
    "reason_codes": ["CSI_MOTION_TRUE"]
  },
  "care": {
    "state_duration_s": 74,
    "sedentary_candidate": false,
    "fall_candidate": false,
    "alert_level": "none"
  },
  "system": {
    "wifi_connected": true,
    "mqtt_connected": true,
    "radar_connected": false,
    "firmware_version": "0.3.0"
  }
}
```

## 4. 字段定义

### 4.1 CSI 字段

| 字段 | 类型 | 含义 | 来源 |
|---|---|---|---|
| `available` | bool | CSI 数据是否可用 | 系统状态 |
| `trained` | bool | 是否完成当前环境训练/标定 | 项目状态 |
| `presence` | bool/null | 官方算法人体存在判断 | `someone_status` |
| `motion` | bool/null | 官方算法人体运动判断 | `move_status` |
| `motion_level` | enum | `low/medium/high/unknown` | 项目派生 |
| `waveform_wander` | number/null | 存在相关波形漂移特征 | 官方输出 |
| `wander_average` | number/null | 波形漂移均值 | 官方输出 |
| `someone_threshold` | number/null | 存在判断阈值 | 官方输出/训练结果 |
| `waveform_jitter` | number/null | 运动相关波形抖动特征 | 官方输出 |
| `jitter_median` | number/null | 抖动中值 | 官方输出 |
| `move_threshold` | number/null | 运动判断阈值 | 官方输出/训练结果 |
| `activity_score` | integer | 0-100 相对活动强度 | 项目派生，不是概率 |
| `micro_motion_level` | enum | `unknown/low/medium/high` | 项目定性派生 |

### 4.2 LD2410D 字段

| 字段 | 类型 | 含义 |
|---|---|---|
| `available` | bool | 雷达是否接入并持续收到有效帧 |
| `presence` | bool/null | 雷达人体存在状态 |
| `motion` | bool/null | 雷达运动状态 |
| `distance_m` | number/null | 手册和当前模式能提供时的目标距离 |
| `moving_energy` | integer/null | 移动目标能量，协议提供时使用 |
| `stationary_energy` | integer/null | 静止目标能量，协议提供时使用 |

雷达不可用示例：

```json
{
  "available": false,
  "presence": null,
  "motion": null,
  "distance_m": null,
  "moving_energy": null,
  "stationary_energy": null
}
```

### 4.3 融合字段

`fusion.motion` 枚举：

```text
none
still
active
unknown
```

`fusion.event` 枚举：

```text
empty
active
still
uncertain
long_still
sedentary_candidate
fall_candidate
sensor_degraded
```

`fusion.mode` 枚举：

```text
csi_only
radar_only_degraded
csi_radar
unavailable
```

常用 `reason_codes`：

```text
CSI_PRESENCE_TRUE
CSI_MOTION_TRUE
CSI_ACTIVITY_HIGH
CSI_MICRO_MOTION_PRESENT
RADAR_PRESENCE_TRUE
RADAR_MOTION_TRUE
RADAR_UNAVAILABLE
CSI_UNAVAILABLE
SENSORS_AGREE
SENSORS_CONFLICT
STATE_DURATION_EXCEEDED
STRONG_ACTIVITY_THEN_STILL
```

## 5. 当前状态消息

`state` 主题使用精简消息：

```json
{
  "schema_version": "1.0",
  "device_id": "esp32c5-csi-demo",
  "timestamp_ms": 1784370000000,
  "presence": true,
  "motion": "active",
  "event": "active",
  "activity_score": 28,
  "micro_motion_level": "unknown",
  "radar_available": false,
  "state_duration_s": 74,
  "reason_codes": ["CSI_MOTION_TRUE", "RADAR_UNAVAILABLE"]
}
```

## 6. 事件消息

只有状态切换或需要处理的事件才发布：

```json
{
  "schema_version": "1.0",
  "event_id": "esp32c5-csi-demo-1024-fall_candidate",
  "device_id": "esp32c5-csi-demo",
  "timestamp_ms": 1784370000000,
  "event": "fall_candidate",
  "previous_event": "active",
  "presence": true,
  "motion": "still",
  "state_duration_s": 45,
  "activity_score": 8,
  "radar_available": true,
  "radar_presence": true,
  "reason_codes": [
    "STRONG_ACTIVITY_THEN_STILL",
    "STATE_DURATION_EXCEEDED",
    "RADAR_PRESENCE_TRUE"
  ],
  "requires_notification": true
}
```

大模型只消费 `event` 消息或经过聚合的每日摘要，不消费每秒高频遥测。

## 7. 系统状态消息

```json
{
  "schema_version": "1.0",
  "device_id": "esp32c5-csi-demo",
  "online": true,
  "firmware_version": "0.3.0",
  "wifi_connected": true,
  "mqtt_connected": true,
  "csi_available": true,
  "radar_available": false,
  "timestamp_ms": 1784370000000
}
```

MQTT Last Will 应发布：

```json
{
  "schema_version": "1.0",
  "device_id": "esp32c5-csi-demo",
  "online": false
}
```

## 8. 白名单下行命令

```json
{
  "schema_version": "1.0",
  "command_id": "cmd-1001",
  "command": "request_status",
  "params": {}
}
```

允许命令：

```text
request_status
acknowledge_alert
set_sedentary_threshold
enable_local_alarm
disable_local_alarm
```

禁止大模型直接下发：

- 修改 CSI 核心阈值。
- 清除历史日志。
- 关闭所有安全提醒。
- 执行任意 shell 命令。

## 9. 兼容当前 L3 JSON

当前 `dashboard_state.json` 仍可保留以下旧字段以兼容仪表盘：

```text
presence
motion
csi_state
csi_presence
csi_motion
motion_level
fused_presence
fused_motion
fused_event
radar_presence
radar_motion
radar_distance_m
energy
state
event
raw_bytes
radar.jitter
```

升级方法：

1. 桥接脚本先同时输出旧字段和 v1 嵌套字段。
2. 仪表盘切换到 v1 后，保留旧字段一个版本周期。
3. 所有成员确认后再删除旧字段。

## 10. 版本管理规则

- 新增可选字段：小版本升级，例如 `1.1`。
- 删除字段或修改字段含义：大版本升级，例如 `2.0`。
- 字段没有数据时使用 `null`，不得改变字段含义。
- 枚举新增值时必须更新本文档和测试样例。
- 修改协议必须同时修改回放数据和消费者测试。
