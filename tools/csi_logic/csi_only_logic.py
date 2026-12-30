from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


DEVICE_ID = "esp32c5-csi-demo"


@dataclass(frozen=True)
class CsiSample:
    available: bool
    presence: bool | None
    motion: bool | None
    activity_score: int
    micro_motion_level: str = "unknown"


@dataclass
class CareTracker:
    base_event: str | None = None
    previous_event: str | None = None
    state_duration_s: int = 0
    strong_activity_seen: bool = False
    emitted: set[str] = field(default_factory=set)


def clamp_activity_score(value: int | float | None) -> int:
    if value is None:
        return 0
    return max(0, min(100, int(round(value))))


def classify_csi(sample: CsiSample, *, strong_activity_score: int = 70) -> dict[str, Any]:
    activity_score = clamp_activity_score(sample.activity_score)

    if not sample.available:
        return {
            "presence": None,
            "motion": "unknown",
            "event": "sensor_degraded",
            "mode": "unavailable",
            "reason_codes": ["CSI_UNAVAILABLE", "RADAR_UNAVAILABLE"],
            "activity_score": activity_score,
            "micro_motion_level": sample.micro_motion_level,
        }

    reason_codes = ["RADAR_UNAVAILABLE"]
    if sample.presence is True:
        reason_codes.append("CSI_PRESENCE_TRUE")
    if sample.motion is True:
        reason_codes.append("CSI_MOTION_TRUE")
    if activity_score >= strong_activity_score:
        reason_codes.append("CSI_ACTIVITY_HIGH")

    presence = bool(sample.presence or sample.motion)
    if sample.motion is True:
        motion = "active"
        event = "active"
    elif presence:
        motion = "still"
        event = "still"
    else:
        motion = "none"
        event = "empty"

    return {
        "presence": presence,
        "motion": motion,
        "event": event,
        "mode": "csi_only",
        "reason_codes": reason_codes,
        "activity_score": activity_score,
        "micro_motion_level": sample.micro_motion_level,
    }


def update_care_tracker(
    tracker: CareTracker,
    state: dict[str, Any],
    *,
    delta_seconds: int = 1,
    strong_activity_score: int = 70,
    fall_quiet_seconds: int = 30,
    long_still_seconds: int = 300,
    sedentary_seconds: int = 1800,
) -> dict[str, Any]:
    base_event = state["event"]
    activity_score = clamp_activity_score(state.get("activity_score"))

    if base_event != tracker.base_event:
        tracker.previous_event = tracker.base_event
        tracker.base_event = base_event
        tracker.state_duration_s = 0
        tracker.emitted.clear()
    else:
        tracker.state_duration_s += max(0, delta_seconds)

    if base_event == "active" and activity_score >= strong_activity_score:
        tracker.strong_activity_seen = True

    if base_event in {"empty", "uncertain", "sensor_degraded"}:
        tracker.strong_activity_seen = False
        return {
            "state_duration_s": tracker.state_duration_s,
            "care_event": None,
            "care_reason_codes": [],
        }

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

    return {
        "state_duration_s": tracker.state_duration_s,
        "care_event": None,
        "care_reason_codes": [],
    }


def build_state_message(
    state: dict[str, Any],
    care: dict[str, Any],
    *,
    timestamp_ms: int,
    device_id: str = DEVICE_ID,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "device_id": device_id,
        "timestamp_ms": timestamp_ms,
        "presence": state["presence"],
        "motion": state["motion"],
        "event": care.get("care_event") or state["event"],
        "activity_score": state["activity_score"],
        "micro_motion_level": state["micro_motion_level"],
        "radar_available": False,
        "state_duration_s": care["state_duration_s"],
        "reason_codes": state["reason_codes"] + care.get("care_reason_codes", []),
    }


def build_event_message(
    event: str,
    state: dict[str, Any],
    care: dict[str, Any],
    *,
    timestamp_ms: int,
    previous_event: str | None,
    seq: int,
    device_id: str = DEVICE_ID,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "event_id": f"{device_id}-{seq}-{event}",
        "device_id": device_id,
        "timestamp_ms": timestamp_ms,
        "event": event,
        "previous_event": previous_event,
        "presence": state["presence"],
        "motion": state["motion"],
        "state_duration_s": care["state_duration_s"],
        "activity_score": state["activity_score"],
        "radar_available": False,
        "radar_presence": None,
        "reason_codes": state["reason_codes"] + care.get("care_reason_codes", []),
        "requires_notification": event in {"fall_candidate", "sedentary_candidate"},
    }
