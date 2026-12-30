# CSI 参数复测结果

记录时间：2026-07-22

当前版本：暂缓 LD2410D，CSI-only 主线；项目侧已加入自适应空场基线校准。

## 本轮输入

| 场景 | 文件 | 采集时间 | 有效 RADAR_DADA 行数 | motion true rate |
| --- | --- | --- | ---: | ---: |
| 空场 | `E:\iot\testdata\raw\csi_empty.log` | 2026-07-22 14:44:22 | 1278 | 2.35% |
| 有人活动 | `E:\iot\testdata\raw\csi_active.log` | 2026-07-22 14:46:55 | 963 | 98.75% |
| 有人静止 | `E:\iot\testdata\raw\csi_still.log` | 2026-07-22 14:53:15 | 886 | 8.24% |

静止日志去掉开头活动段后，`motion true rate` 约为 1.70%。

## 当前自适应校准规则

规则位置：

```text
E:\iot\tools\csi_bridge\bridge.py
E:\iot\tools\csi_logic\thresholds_v1.json
```

当前参数：

```text
calibration_delay_seconds = 10
baseline_seconds = 30
window_seconds = 8
samples_per_second = 5
presence_z = 0.8
active_z = 1.7
active_instant_z = 2.1
active_std_z = 1.7
stable_seconds = 1
baseline_noise = median_abs_deviation_or_iqr
primary_feature = waveform_jitter
```

运行节奏：

```text
启动 bridge 后前 10 秒用于人员离开；
之后 30 秒采集空场基线；
校准完成后，根据当前 jitter 相对空场基线的变化和滑动窗口输出 empty / still / active。
```

## 本轮结论

本轮日志达到当前 CSI-only 主线继续集成和演示的最低要求：

- 空场误报已明显降低，empty 场景 `motion true rate` 为 2.35%。
- 有人活动可稳定捕捉，active 场景 `motion true rate` 为 98.75%。
- 有人静止阶段不会大量误判为活动，still 全段 `motion true rate` 为 8.24%，去掉开头活动段后约 1.70%。
- 官方 `someone_status` 仍为 0，不建议把官方 presence 字段作为静止存在判断依据。

当前对外表述：

```text
CSI-only 当前版本可稳定区分无人和人体活动；
有人静止存在不是当前 CSI-only 的强项，后续由 LD2410D 或项目侧长期状态逻辑辅助。
```

## 与小丙/小丁联调口径

给小丙：

```text
实时 JSON 继续使用 csi_bridge 输出；
state/event 以项目侧自适应判断为准；
雷达字段仍为空，LD2410D 暂缓。
```

给小丁：

```text
当前可展示自适应空场基线校准、人体活动检测、断开降级 sensor_degraded；
异常通知可使用测试事件或演示阈值事件验证；
不要宣称真实跌倒检测已完成。
```

## 后续替换规则

如果后续更换房间、热点、板子摆放或接入 LD2410D，应重新执行：

```text
1. 空场训练
2. 三状态日志采集
3. analyze_logs.py 统计
4. 更新 threshold_report.md
5. 更新本文件
```

