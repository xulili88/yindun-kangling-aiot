import json
from pathlib import Path

from csi_only_logic import (
    CareTracker,
    CsiSample,
    build_event_message,
    build_state_message,
    classify_csi,
    update_care_tracker,
)


ROOT = Path(__file__).resolve().parents[2]


def test_empty_room_is_empty():
    state = classify_csi(CsiSample(True, False, False, 8))
    assert state["presence"] is False
    assert state["motion"] == "none"
    assert state["event"] == "empty"
    assert state["mode"] == "csi_only"


def test_motion_implies_presence():
    state = classify_csi(CsiSample(True, False, True, 60))
    assert state["presence"] is True
    assert state["motion"] == "active"
    assert state["event"] == "active"
    assert "CSI_MOTION_TRUE" in state["reason_codes"]


def test_presence_without_motion_is_still():
    state = classify_csi(CsiSample(True, True, False, 15))
    assert state["presence"] is True
    assert state["motion"] == "still"
    assert state["event"] == "still"


def test_csi_unavailable_is_sensor_degraded():
    state = classify_csi(CsiSample(False, None, None, 0))
    assert state["presence"] is None
    assert state["motion"] == "unknown"
    assert state["event"] == "sensor_degraded"
    assert state["mode"] == "unavailable"
    assert state["reason_codes"] == ["CSI_UNAVAILABLE", "RADAR_UNAVAILABLE"]


def test_fall_candidate_after_strong_activity_then_still():
    tracker = CareTracker()
    active = classify_csi(CsiSample(True, True, True, 90), strong_activity_score=70)
    still = classify_csi(CsiSample(True, True, False, 10), strong_activity_score=70)

    update_care_tracker(tracker, active, strong_activity_score=70, fall_quiet_seconds=3)
    detected = None
    for _ in range(5):
        result = update_care_tracker(
            tracker,
            still,
            strong_activity_score=70,
            fall_quiet_seconds=3,
        )
        detected = detected or result["care_event"]

    assert detected == "fall_candidate"


def test_long_still_and_sedentary_emit_once_each():
    tracker = CareTracker()
    still = classify_csi(CsiSample(True, True, False, 10))

    emitted = []
    for _ in range(45):
        result = update_care_tracker(
            tracker,
            still,
            long_still_seconds=20,
            sedentary_seconds=40,
        )
        if result["care_event"]:
            emitted.append(result["care_event"])

    assert emitted == ["long_still", "sedentary_candidate"]


def test_state_message_matches_interface_contract_shape():
    tracker = CareTracker()
    state = classify_csi(CsiSample(True, True, False, 10))
    care = update_care_tracker(tracker, state)
    message = build_state_message(state, care, timestamp_ms=1784370000000)

    assert message["schema_version"] == "1.0"
    assert message["device_id"] == "esp32c5-csi-demo"
    assert message["radar_available"] is False
    assert "RADAR_UNAVAILABLE" in message["reason_codes"]


def test_event_message_keeps_radar_fields_disabled():
    state = classify_csi(CsiSample(True, True, False, 8))
    care = {
        "state_duration_s": 45,
        "care_event": "fall_candidate",
        "care_reason_codes": [
            "STRONG_ACTIVITY_THEN_STILL",
            "STATE_DURATION_EXCEEDED",
        ],
    }

    event = build_event_message(
        "fall_candidate",
        state,
        care,
        timestamp_ms=1784370000000,
        previous_event="active",
        seq=1,
    )

    assert event["radar_available"] is False
    assert event["radar_presence"] is None
    assert event["requires_notification"] is True


def test_event_json_samples_are_csi_only_and_valid():
    required_fields = {
        "schema_version",
        "event_id",
        "device_id",
        "timestamp_ms",
        "event",
        "previous_event",
        "presence",
        "motion",
        "state_duration_s",
        "activity_score",
        "radar_available",
        "radar_presence",
        "reason_codes",
        "requires_notification",
    }
    expected_events = {
        "event_fall_candidate.json": "fall_candidate",
        "event_long_still.json": "long_still",
        "event_sedentary_candidate.json": "sedentary_candidate",
    }

    for file_name, expected_event in expected_events.items():
        data = json.loads((ROOT / "testdata" / file_name).read_text(encoding="utf-8"))
        assert required_fields <= data.keys()
        assert data["event"] == expected_event
        assert data["device_id"] == "esp32c5-csi-demo"
        assert data["radar_available"] is False
        assert data["radar_presence"] is None
        assert "RADAR_UNAVAILABLE" in data["reason_codes"]
