# 小乙：CSI 分析与候选事件规则具体操作手册

> 当前版本明确采用 CSI-only 主线并暂缓 LD2410D。小乙不做雷达接线，负责 CSI 字段解释、真实日志分析、阈值建议、久坐/长静止/疑似跌倒候选规则和测试数据。四名成员使用不同电脑，代码和事件样例通过 Git/共享项目目录交付，不依赖小丙使用 Docker 或 Windows HA。

## 1. 你的输入、输出和依赖

【可以立即开始】写 CSI-only 规则、自动测试、事件 JSON。  
【需要等待小甲】真实阈值分析必须等小甲交付三状态日志。  
【需要等待小丙】真实状态机联调要等小丙完成 MQTT/HA。  
【完成后交付】规则和事件样例先交小丙、小丁；阈值报告交小甲、小丙。

交付物：

```text
E:\iot\tools\csi_logic\csi_only_logic.py
E:\iot\tools\csi_logic\test_csi_only_logic.py
E:\iot\tools\csi_logic\analyze_logs.py
E:\iot\tools\csi_logic\thresholds_v1.json
E:\iot\testdata\raw\threshold_report.md
E:\iot\testdata\event_fall_candidate.json
E:\iot\testdata\event_sedentary_candidate.json
```

## 2. 安装环境

【前置条件】无。  
【等待他人】不需要。

安装 Python 3.12 并勾选 PATH，然后：

```powershell
python --version
python -m pip install --upgrade pip
python -m pip install pytest
New-Item -ItemType Directory -Force 'E:\iot\tools\csi_logic' | Out-Null
```

## 3. 先写 CSI-only 规则

【前置条件】Python、pytest 可用。  
【等待他人】不需要。  
【完成后交给】测试通过后交小丙。

创建 `E:\iot\tools\csi_logic\csi_only_logic.py`：

```python
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CsiSample:
    available: bool
    presence: bool | None
    motion: bool | None
    activity_score: int


@dataclass
class CareTracker:
    base_event: str | None = None
    state_duration_s: int = 0
    strong_activity_seen: bool = False
    emitted: set[str] = field(default_factory=set)


def classify_csi(sample: CsiSample) -> dict:
    if not sample.available:
        return {
            "presence": None,
            "motion": "unknown",
            "event": "sensor_degraded",
            "mode": "unavailable",
            "reason_codes": ["CSI_UNAVAILABLE", "RADAR_UNAVAILABLE"],
        }

    reasons = ["RADAR_UNAVAILABLE"]
    if sample.presence:
        reasons.append("CSI_PRESENCE_TRUE")
    if sample.motion:
        reasons.append("CSI_MOTION_TRUE")
    if sample.activity_score >= 70:
        reasons.append("CSI_ACTIVITY_HIGH")

    presence = bool(sample.presence or sample.motion)
    motion = "active" if sample.motion else "still" if presence else "none"
    event = "active" if motion == "active" else "still" if motion == "still" else "empty"
    return {
        "presence": presence,
        "motion": motion,
        "event": event,
        "mode": "csi_only",
        "reason_codes": reasons,
    }


def update_care_tracker(
    tracker: CareTracker,
    state: dict,
    *,
    activity_score: int,
    delta_seconds: int = 1,
    strong_activity_score: int = 70,
    fall_quiet_seconds: int = 30,
    long_still_seconds: int = 300,
    sedentary_seconds: int = 1800,
) -> dict:
    base_event = state["event"]
    if base_event != tracker.base_event:
        tracker.base_event = base_event
        tracker.state_duration_s = 0
        tracker.emitted.clear()
    else:
        tracker.state_duration_s += delta_seconds

    if base_event == "active" and activity_score >= strong_activity_score:
        tracker.strong_activity_seen = True

    if base_event in ("empty", "uncertain", "sensor_degraded"):
        tracker.strong_activity_seen = False
        return {"state_duration_s": tracker.state_duration_s, "care_event": None}

    if base_event == "still":
        if (
            tracker.strong_activity_seen
            and tracker.state_duration_s >= fall_quiet_seconds
            and "fall_candidate" not in tracker.emitted
        ):
            tracker.emitted.add("fall_candidate")
            tracker.strong_activity_seen = False
            return {
                "state_duration_s": tracker.state_duration_s,
                "care_event": "fall_candidate",
                "care_reason_codes": [
                    "STRONG_ACTIVITY_THEN_STILL",
                    "STATE_DURATION_EXCEEDED",
                ],
            }

        if (
            tracker.state_duration_s >= sedentary_seconds
            and "sedentary_candidate" not in tracker.emitted
        ):
            tracker.emitted.add("sedentary_candidate")
            return {
                "state_duration_s": tracker.state_duration_s,
                "care_event": "sedentary_candidate",
                "care_reason_codes": ["STATE_DURATION_EXCEEDED"],
            }

        if (
            tracker.state_duration_s >= long_still_seconds
            and "long_still" not in tracker.emitted
        ):
            tracker.emitted.add("long_still")
            return {
                "state_duration_s": tracker.state_duration_s,
                "care_event": "long_still",
                "care_reason_codes": ["STATE_DURATION_EXCEEDED"],
            }

    return {"state_duration_s": tracker.state_duration_s, "care_event": None}
```

创建 `E:\iot\tools\csi_logic\test_csi_only_logic.py`：

```python
from csi_only_logic import CareTracker, CsiSample, classify_csi, update_care_tracker


def test_empty():
    assert classify_csi(CsiSample(True, False, False, 8))["event"] == "empty"


def test_motion_implies_presence():
    state = classify_csi(CsiSample(True, False, True, 60))
    assert state["presence"] is True
    assert state["event"] == "active"


def test_still():
    assert classify_csi(CsiSample(True, True, False, 15))["event"] == "still"


def test_degraded():
    assert classify_csi(CsiSample(False, None, None, 0))["event"] == "sensor_degraded"


def test_fall_candidate_demo_threshold():
    tracker = CareTracker()
    active = classify_csi(CsiSample(True, True, True, 90))
    still = classify_csi(CsiSample(True, True, False, 10))
    update_care_tracker(tracker, active, activity_score=90, fall_quiet_seconds=3)
    detected = None
    for _ in range(5):
        result = update_care_tracker(tracker, still, activity_score=10, fall_quiet_seconds=3)
        detected = detected or result["care_event"]
    assert detected == "fall_candidate"
```

运行：

```powershell
cd E:\iot\tools\csi_logic
pytest -q
```

预期 `5 passed`。

## 4. 创建事件样例

【前置条件】规则测试通过。  
【等待他人】不需要。  
【完成后交给】立即交小丙和小丁，他们可以先开发，不等待小甲。

创建 `E:\iot\testdata\event_fall_candidate.json`：

```json
{
  "schema_version": "1.0",
  "event_id": "demo-001-fall_candidate",
  "device_id": "esp32c5-csi-demo",
  "timestamp_ms": 1784370000000,
  "event": "fall_candidate",
  "previous_event": "active",
  "presence": true,
  "motion": "still",
  "state_duration_s": 45,
  "activity_score": 8,
  "radar_available": false,
  "radar_presence": null,
  "reason_codes": ["STRONG_ACTIVITY_THEN_STILL", "STATE_DURATION_EXCEEDED", "RADAR_UNAVAILABLE"],
  "requires_notification": true
}
```

创建 `E:\iot\testdata\event_sedentary_candidate.json`：

```json
{
  "schema_version": "1.0",
  "event_id": "demo-002-sedentary_candidate",
  "device_id": "esp32c5-csi-demo",
  "timestamp_ms": 1784373600000,
  "event": "sedentary_candidate",
  "previous_event": "still",
  "presence": true,
  "motion": "still",
  "state_duration_s": 1800,
  "activity_score": 6,
  "radar_available": false,
  "radar_presence": null,
  "reason_codes": ["CSI_PRESENCE_TRUE", "STATE_DURATION_EXCEEDED", "RADAR_UNAVAILABLE"],
  "requires_notification": true
}
```

【第一次交付给小丙、小丁】代码、测试结果、两个事件 JSON。明确说明：“这是接口和演示样例，真实阈值需等待小甲日志。”

四个人使用不同电脑，交付时必须提交或发送完整文件，不能只告诉对方自己电脑上的 `E:\iot\...` 路径。小丙和小丁收到后，都应把文件放到各自项目副本中的相同相对位置：

```text
tools\csi_logic\csi_only_logic.py
testdata\event_fall_candidate.json
testdata\event_sedentary_candidate.json
testdata\event_long_still.json
```

【这一步在干什么】统一相对路径，让小丙和小丁在各自电脑上可以直接运行手册命令；部署方式不同不会改变规则接口。

## 5. 接收小甲日志并分析

【前置条件】小甲交付三状态日志和环境记录。  
【等待他人】本节必须等待小甲；等待期间第 3、4 节继续完成。  
【完成后交给】报告交小甲、小丙，摘要交小丁。

检查：

```powershell
Get-Item 'E:\iot\testdata\raw\csi_empty.log'
Get-Item 'E:\iot\testdata\raw\csi_active.log'
Get-Item 'E:\iot\testdata\raw\csi_still.log'
```

字段顺序：

```text
RADAR_DADA, seq, timestamp, waveform_wander, wander_average,
someone_threshold, someone_status, waveform_jitter, jitter_median,
move_threshold, move_status
```

`waveform_jitter` 不是距离，`activity_score` 不是概率，`move_status=true` 不代表跌倒。

创建 `E:\iot\tools\csi_logic\analyze_logs.py`：

```python
from __future__ import annotations

import argparse
import statistics
from pathlib import Path


def parse_log(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "RADAR_DADA" not in line:
            continue
        parts = [part.strip() for part in line[line.find("RADAR_DADA"):].split(",")]
        if len(parts) < 11:
            continue
        try:
            rows.append({
                "wander": float(parts[3]),
                "someone_threshold": float(parts[5]),
                "someone_status": int(float(parts[6])),
                "jitter": float(parts[7]),
                "move_threshold": float(parts[9]),
                "move_status": int(float(parts[10])),
            })
        except ValueError:
            continue
    return rows


def describe(values: list[float]) -> str:
    if not values:
        return "no data"
    return f"min={min(values):.6f}, median={statistics.median(values):.6f}, mean={statistics.fmean(values):.6f}, max={max(values):.6f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    for name in args.files:
        path = Path(name)
        rows = parse_log(path)
        print(f"\n=== {path.name}: {len(rows)} rows ===")
        print("wander:", describe([row["wander"] for row in rows]))
        print("jitter:", describe([row["jitter"] for row in rows]))
        if rows:
            print("presence true rate:", sum(row["someone_status"] for row in rows) / len(rows))
            print("motion true rate:", sum(row["move_status"] for row in rows) / len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

运行：

```powershell
cd E:\iot\tools\csi_logic
python analyze_logs.py E:\iot\testdata\raw\csi_empty.log E:\iot\testdata\raw\csi_active.log E:\iot\testdata\raw\csi_still.log
```

创建 `E:\iot\testdata\raw\threshold_report.md`，填写三种场景的样本数、wander/jitter 范围、presence/motion 命中或误报比例、建议一次修改的参数和当前限制。

【第二次交付给小甲、小丙】`threshold_report.md`。小甲按建议复测，小丙把阈值做成配置项。

## 6. 正式阈值与演示阈值

【前置条件】小甲完成复测。  
【等待他人】需要等待小甲复测结果。  
【完成后交给】`thresholds_v1.json` 交小丙；文字限制交小丁。

初始正式值：强活动 70、疑似跌倒静止 30 秒、长静止 300 秒、久坐 1800 秒。联调可临时使用 55、10 秒、20 秒、40 秒，但截图和报告必须注明“演示阈值”。

创建 `E:\iot\tools\csi_logic\thresholds_v1.json`：

```json
{
  "version": "1.0",
  "formal": {
    "strong_activity_score": 70,
    "fall_quiet_seconds": 30,
    "long_still_seconds": 300,
    "sedentary_seconds": 1800
  },
  "demo": {
    "strong_activity_score": 55,
    "fall_quiet_seconds": 10,
    "long_still_seconds": 20,
    "sedentary_seconds": 40
  }
}
```

## 7. 与小丙联调

【前置条件】小丙 Windows MQTT/HA 回放通过；小甲 CSI bridge 和 HTTP 8088 实时 JSON 已运行。
【需要同时在线】小甲、小乙、小丙。  
【完成后交给】候选事件截图、原因码和限制交小丁。

逐项测试：空房 `empty`、走动 `active`、静坐 `still`、长静止 `long_still`、久坐 `sedentary_candidate`、强活动后安全坐下静止 `fall_candidate`、C5 断开 `sensor_degraded`。

禁止真人摔倒。候选事件必须包含 `event_id`、`previous_event`、持续时间、活动强度、`radar_available=false`、原因码和 `requires_notification=true`。

## 8. 给小丁的固定术语

【前置条件】候选事件联调通过。  
【交付给】小丁。

必须使用“疑似跌倒候选”“强活动后持续静止”“需要人工确认”“微动定性趋势”。禁止写“确认跌倒”“跌倒概率”“呼吸率”“医疗诊断”“雷达已经过滤干扰”。

## 9. 完成标准

```text
[ ] 规则代码和 pytest 通过
[ ] 两个事件样例已交小丙、小丁
[ ] 已收到并分析小甲三状态日志
[ ] threshold_report.md 已交小甲、小丙
[ ] 正式与演示阈值已分开
[ ] 与小丙完成真实候选事件联调
[ ] 所有事件保持 radar_available=false
```
