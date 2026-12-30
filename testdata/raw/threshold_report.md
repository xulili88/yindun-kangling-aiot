# CSI-only threshold report v3

生成时间：2026-07-22

当前版本：暂缓 LD2410D，CSI-only 主线；已加入项目侧自适应空场基线校准层。

## 输入文件

- `E:\iot\testdata\raw\csi_empty.log`
- `E:\iot\testdata\raw\csi_active.log`
- `E:\iot\testdata\raw\csi_still.log`

文件时间：

| 文件 | LastWriteTime |
| --- | --- |
| `csi_empty.log` | 2026-07-22 14:44:22 |
| `csi_active.log` | 2026-07-22 14:46:55 |
| `csi_still.log` | 2026-07-22 14:53:15 |

## 字段说明

`RADAR_DADA` 字段顺序：

```text
RADAR_DADA, seq, timestamp, waveform_wander, wander_average,
someone_threshold, someone_status, waveform_jitter, jitter_median,
move_threshold, move_status
```

注意：

- `waveform_jitter` 不是距离。
- `move_status=true` 只能表示当前 CSI 波动被判断为运动，不能直接表示跌倒。
- 当前为 CSI-only，`radar_available=false`，雷达字段必须保持空值或不可用状态。
- 当前日志中 `someone_status` 仍为 0，因此静止存在不能只依赖官方 presence 字段。

## 统计结果

| 场景 | 样本数 | wander 范围 | jitter 范围 | presence true rate | motion true rate |
| --- | ---: | --- | --- | ---: | ---: |
| empty | 1278 | min=0.000000, median=0.000000, mean=0.000000, max=0.000000 | min=0.000015, median=0.000396, mean=0.000527, max=0.011751 | 0.00% | 2.35% |
| active | 963 | min=0.000000, median=0.000000, mean=0.000000, max=0.000000 | min=0.000108, median=0.006252, mean=0.013504, max=0.263406 | 0.00% | 98.75% |
| still | 886 | min=0.000000, median=0.000000, mean=0.000000, max=0.000000 | min=0.000032, median=0.000247, mean=0.000717, max=0.020031 | 0.00% | 8.24% |

## 分位数补充

| 场景 | jitter P50 | jitter P75 | jitter P90 | jitter P95 | jitter P99 | max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| empty | 0.000396 | 0.000636 | 0.000914 | 0.001151 | 0.002218 | 0.011751 |
| active | 0.006252 | 0.011828 | 0.025216 | 0.040154 | 0.183138 | 0.263406 |
| still all | 0.000247 | 0.000425 | 0.000867 | 0.003613 | 0.010108 | 0.020031 |
| still after first 120 rows | 0.000221 | 0.000360 | 0.000533 | 0.000728 | 0.002868 | 0.014980 |

## 结论

本轮三状态日志质量明显优于 v2，可以作为当前 CSI-only 主线的有效基准数据。

关键结论：

- empty 的 `motion true rate` 从上一轮的 65.68% 降到 2.35%，空场误报已明显压低。
- active 的 `motion true rate` 为 98.75%，有人活动可以稳定捕捉。
- still 全段 `motion true rate` 为 8.24%；去掉开头活动段后约为 1.70%，静止阶段基本不会被误判为活动。
- active 的 jitter 中位数为 0.006252，明显高于 empty 的 0.000396 和 still 的 0.000247。
- `someone_status` 仍为 0，说明官方 presence 字段仍不能稳定承担“有人静止存在”判断。

因此当前可正式表述为：

```text
CSI-only 当前版本可稳定区分无人和人体活动；
有人静止存在不是当前 CSI-only 的强项，后续由 LD2410D 或项目侧长期状态逻辑辅助。
```

## 当前建议

当前日志已经达到继续集成/演示的最低要求，不建议继续大幅调整官方训练参数。

建议保持：

- 当前 ESP32-C5 和热点/路由器摆放方式。
- 当前空场训练方式。
- 当前项目侧自适应基线校准参数。

如果后续重新部署到不同房间，应重新做：

```text
10 秒离场缓冲
30 秒空场基线校准
empty / active / still 三状态复测
```

## 给小丙的规则

小丙可以继续使用当前实时 JSON 接入 MQTT/HA：

```text
source = csi_bridge
radar_available / 雷达字段为空
state/event 以项目侧自适应判断输出为准
```

验收重点：

- `empty`：无人状态稳定。
- `active`：有人走动、挥手、转身时活动强度升高。
- `sensor_degraded`：小甲停止 CSI bridge 后，小丙 3 秒左右进入降级状态。
- 异常通知：用测试事件或演示阈值验证，不宣称真实跌倒已完成。

## 给小丁的材料表述

建议写入项目亮点：

```text
针对 Wi-Fi CSI 易受环境影响的问题，系统加入部署阶段空场基线校准机制。
系统保留乐鑫 esp-radar 原始输出，同时在项目侧基于当前环境基线、相对扰动和滑动窗口输出更稳定的 CSI-only 状态。
```

风险边界：

```text
当前 CSI-only 版本对人体活动检测稳定；
静止存在和疑似跌倒仍采用候选事件表述，后续由 LD2410D 辅助校验增强。
```

## 当前阈值记录

正式事件阈值仍保留：

```text
strong_activity_score = 70
fall_quiet_seconds = 30
long_still_seconds = 300
sedentary_seconds = 1800
```

联调演示阈值可使用：

```text
strong_activity_score = 55
fall_quiet_seconds = 10
long_still_seconds = 20
sedentary_seconds = 40
```

项目侧自适应校准参数见：

```text
E:\iot\tools\csi_logic\thresholds_v1.json
```

所有使用演示阈值的截图和说明必须明确标注“演示阈值”。

