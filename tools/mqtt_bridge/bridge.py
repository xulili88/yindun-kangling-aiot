from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


DEFAULT_STATE_PATH = (
    Path(__file__).resolve().parents[1]
    / "local_dashboard"
    / "static"
    / "dashboard_state.json"
)
CST = timezone(timedelta(hours=8))
NOTIFICATION_EVENTS = {"fall_candidate", "sedentary_candidate", "long_still"}
QUIET_EVENTS = {"empty", "still", "active", "presence", "motion", "static_by_ld2410d"}


def load_mqtt():
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        print("Missing dependency: paho-mqtt")
        print("Install it with:")
        print("  python -m pip install paho-mqtt")
        raise SystemExit(2)

    return mqtt


def now_ms() -> int:
    return int(time.time() * 1000)


def motion_name(payload: dict[str, Any]) -> str:
    if payload.get("state") == "active" or payload.get("fused_motion") is True or payload.get("motion") is True:
        return "active"
    if payload.get("state") == "still" or payload.get("fused_presence") is True or payload.get("presence") is True:
        return "still"
    if payload.get("state") == "calibrating":
        return "unknown"
    return "none"


def event_name(payload: dict[str, Any]) -> str:
    state = str(payload.get("state") or "")
    care_event = payload.get("care_event")
    if care_event:
        return str(care_event)

    event = str(payload.get("event") or payload.get("fused_event") or state or "empty")

    if event == "motion":
        return "active"
    if event == "presence":
        return "still" if state != "empty" else "empty"
    if event == "static_by_ld2410d":
        return "still"
    if event in QUIET_EVENTS:
        return state if state in {"empty", "still", "active"} else event
    return event


def parse_payload_time(payload: dict[str, Any]) -> float | None:
    ts = payload.get("ts")
    if not ts:
        return None
    try:
        return datetime.fromisoformat(str(ts)).timestamp()
    except ValueError:
        return None


def is_payload_stale(payload: dict[str, Any], *, max_age_s: float) -> bool:
    payload_time = parse_payload_time(payload)
    if payload_time is None:
        return False
    return time.time() - payload_time > max_age_s


def stale_state_message(args: argparse.Namespace, *, timestamp_ms: int) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "device_id": args.device_id,
        "timestamp_ms": timestamp_ms,
        "presence": None,
        "motion": "unknown",
        "event": "sensor_degraded",
        "activity_score": 0,
        "micro_motion_level": "unknown",
        "radar_available": False,
        "radar_presence": None,
        "state_duration_s": 0,
        "reason_codes": ["CSI_UNAVAILABLE", "RADAR_UNAVAILABLE", "STATE_FILE_STALE"],
        "source": "stale",
        "classification_mode": "unavailable",
    }


class StableEventFilter:
    def __init__(self) -> None:
        self.stable_event: str | None = None
        self.stable_started_at = time.monotonic()
        self.candidate_event: str | None = None
        self.candidate_started_at = time.monotonic()

    def update(
        self,
        raw_event: str,
        *,
        now: float,
        normal_debounce_s: float,
        active_debounce_s: float,
    ) -> tuple[str, int]:
        if raw_event in NOTIFICATION_EVENTS or raw_event == "sensor_degraded":
            if raw_event != self.stable_event:
                self.stable_event = raw_event
                self.stable_started_at = now
                self.candidate_event = None
            return raw_event, int(max(0, now - self.stable_started_at))

        if self.stable_event is None:
            self.stable_event = raw_event
            self.stable_started_at = now
            return raw_event, 0

        if raw_event == self.stable_event:
            self.candidate_event = None
            return self.stable_event, int(max(0, now - self.stable_started_at))

        if raw_event != self.candidate_event:
            self.candidate_event = raw_event
            self.candidate_started_at = now

        required_s = active_debounce_s if raw_event == "active" else normal_debounce_s
        if now - self.candidate_started_at >= required_s:
            self.stable_event = raw_event
            self.stable_started_at = now
            self.candidate_event = None

        return self.stable_event, int(max(0, now - self.stable_started_at))


def stabilized_payload(payload: dict[str, Any], event: str) -> dict[str, Any]:
    if event not in {"empty", "still", "active", "sensor_degraded"}:
        return payload

    stable = dict(payload)
    if event == "active":
        stable.update(
            {
                "state": "active",
                "event": "motion",
                "fused_event": "active",
                "presence": True,
                "motion": True,
                "fused_presence": True,
                "fused_motion": True,
            }
        )
    elif event == "still":
        stable.update(
            {
                "state": "still",
                "event": "presence",
                "fused_event": "still",
                "presence": True,
                "motion": False,
                "fused_presence": True,
                "fused_motion": False,
            }
        )
    elif event == "empty":
        stable.update(
            {
                "state": "empty",
                "event": "empty",
                "fused_event": "empty",
                "presence": False,
                "motion": False,
                "fused_presence": False,
                "fused_motion": False,
            }
        )
    return stable


def radar_available(payload: dict[str, Any]) -> bool:
    if payload.get("radar_presence") is not None:
        return True
    radar = payload.get("radar") or {}
    return radar.get("ld2410d_presence") is not None


def reason_codes(payload: dict[str, Any]) -> list[str]:
    reasons: list[str] = []

    if payload.get("csi_presence") is True:
        reasons.append("CSI_PRESENCE_TRUE")
    if payload.get("csi_motion") is True:
        reasons.append("CSI_MOTION_TRUE")
    if int(payload.get("activity_score") or payload.get("energy") or 0) >= 70:
        reasons.append("CSI_ACTIVITY_HIGH")
    if payload.get("radar_presence") is True:
        reasons.append("RADAR_PRESENCE_TRUE")
    if payload.get("radar_presence") is None:
        reasons.append("RADAR_UNAVAILABLE")
    if payload.get("radar_assist_active") is True:
        reasons.append("RADAR_ASSIST_STATIC")
    if not reasons:
        reasons.append("SENSORS_CLEAR")

    return reasons


def build_state_message(
    payload: dict[str, Any],
    *,
    state_duration_s: int,
    timestamp_ms: int,
) -> dict[str, Any]:
    device_id = str(payload.get("device_id") or "esp32c5-csi-demo")
    event = event_name(payload)
    motion = motion_name(payload)
    presence = bool(payload.get("fused_presence") or payload.get("presence") or payload.get("fused_motion") or payload.get("motion"))
    activity_score = int(max(0, min(100, int(payload.get("activity_score") or payload.get("energy") or 0))))
    radar_presence = payload.get("radar_presence")
    device_duration = payload.get("state_duration_s")
    if event in NOTIFICATION_EVENTS and isinstance(device_duration, (int, float)) and device_duration >= 0:
        state_duration_s = int(device_duration)

    return {
        "schema_version": "1.0",
        "device_id": device_id,
        "timestamp_ms": timestamp_ms,
        "presence": presence,
        "motion": motion,
        "event": event,
        "activity_score": activity_score,
        "micro_motion_level": str(payload.get("motion_level") or "unknown"),
        "radar_available": radar_available(payload),
        "radar_presence": radar_presence,
        "state_duration_s": state_duration_s,
        "reason_codes": reason_codes(payload),
        "source": str(payload.get("source") or "unknown"),
        "classification_mode": str(payload.get("classification_mode") or ""),
    }


def build_telemetry_message(payload: dict[str, Any], *, timestamp_ms: int) -> dict[str, Any]:
    radar = payload.get("radar") or {}
    return {
        "schema_version": "1.0",
        "device_id": str(payload.get("device_id") or "esp32c5-csi-demo"),
        "timestamp_ms": timestamp_ms,
        "csi": {
            "presence": payload.get("csi_presence"),
            "motion": payload.get("csi_motion"),
            "motion_level": payload.get("motion_level"),
            "waveform_wander": radar.get("wander"),
            "waveform_jitter": radar.get("jitter"),
            "someone_threshold": radar.get("someone_threshold"),
            "move_threshold": radar.get("move_threshold"),
            "activity_score": payload.get("activity_score") or payload.get("energy"),
        },
        "radar": {
            "available": radar_available(payload),
            "presence": payload.get("radar_presence"),
            "source": payload.get("radar_source"),
            "gpio_presence": payload.get("radar_gpio_presence"),
            "assist_active": payload.get("radar_assist_active"),
        },
        "fusion": {
            "presence": payload.get("fused_presence"),
            "motion": motion_name(payload),
            "event": event_name(payload),
            "source": payload.get("source"),
        },
    }


def build_event_message(
    state_msg: dict[str, Any],
    *,
    previous_event: str | None,
    seq: int,
) -> dict[str, Any]:
    event = str(state_msg["event"])
    device_id = str(state_msg["device_id"])
    return {
        "schema_version": "1.0",
        "event_id": f"{device_id}-{seq}-{event}",
        "device_id": device_id,
        "timestamp_ms": state_msg["timestamp_ms"],
        "event": event,
        "previous_event": previous_event,
        "presence": state_msg["presence"],
        "motion": state_msg["motion"],
        "state_duration_s": state_msg["state_duration_s"],
        "activity_score": state_msg["activity_score"],
        "radar_available": state_msg["radar_available"],
        "radar_presence": state_msg["radar_presence"],
        "reason_codes": state_msg["reason_codes"],
        "requires_notification": event in NOTIFICATION_EVENTS,
    }


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as exc:
        print(f"dashboard_state.json is not valid JSON yet: {exc}")
        return None
    except OSError as exc:
        print(f"Cannot read {path}: {exc}")
        return None


def post_event(url: str, event_msg: dict[str, Any]) -> None:
    body = json.dumps(event_msg, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            print(f"HTTP alert POST {url} -> {response.status}")
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"HTTP alert POST failed: {exc}")


def make_client(mqtt, client_id: str):
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    except Exception:
        return mqtt.Client(client_id=client_id)


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish local C5/CSI dashboard_state.json to MQTT/HA.")
    parser.add_argument("--state-file", type=Path, default=DEFAULT_STATE_PATH)
    parser.add_argument("--host", default="127.0.0.1", help="MQTT broker host, for example 小丙电脑 IPv4")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default="")
    parser.add_argument("--password", default="")
    parser.add_argument("--device-id", default="esp32c5-csi-demo")
    parser.add_argument("--topic-prefix", default="yindun/v1")
    parser.add_argument("--poll-interval", type=float, default=0.2)
    parser.add_argument("--publish-interval", type=float, default=1.0)
    parser.add_argument("--max-state-age", type=float, default=5.0, help="Mark the device offline when dashboard_state.json is older than this many seconds.")
    parser.add_argument("--normal-debounce", type=float, default=0.8, help="Seconds a normal state must persist before MQTT/HA switches to it.")
    parser.add_argument("--active-debounce", type=float, default=1.5, help="Seconds active must persist before MQTT/HA switches to active.")
    parser.add_argument("--alert-url", default="", help="Optional HTTP POST endpoint for notification events.")
    args = parser.parse_args()

    mqtt = load_mqtt()
    client_id = f"{args.device_id}-mqtt-bridge"
    client = make_client(mqtt, client_id)

    if args.username:
        client.username_pw_set(args.username, args.password)

    base_topic = f"{args.topic_prefix}/{args.device_id}"
    status_topic = f"{base_topic}/status"
    state_topic = f"{base_topic}/state"
    telemetry_topic = f"{base_topic}/telemetry"
    event_topic = f"{base_topic}/event"

    offline = {
        "schema_version": "1.0",
        "device_id": args.device_id,
        "online": False,
        "mqtt_connected": False,
        "timestamp_ms": now_ms(),
    }
    client.will_set(status_topic, json.dumps(offline, ensure_ascii=False), qos=1, retain=True)

    print(f"Reading state file: {args.state_file}")
    print(f"Publishing MQTT to {args.host}:{args.port}")
    print(f"State topic: {state_topic}")
    print(f"Event topic: {event_topic}")

    client.connect(args.host, args.port, keepalive=30)
    client.loop_start()

    online = {
        "schema_version": "1.0",
        "device_id": args.device_id,
        "online": True,
        "mqtt_connected": True,
        "timestamp_ms": now_ms(),
        "bridge_started_at": datetime.now(CST).isoformat(timespec="seconds"),
    }
    client.publish(status_topic, json.dumps(online, ensure_ascii=False), qos=1, retain=True)

    last_body = ""
    last_publish_at = 0.0
    last_event: str | None = None
    stable_filter = StableEventFilter()
    seq = 0

    try:
        while True:
            payload = read_json(args.state_file)
            if payload is None:
                time.sleep(args.poll_interval)
                continue

            timestamp_ms = now_ms()
            now = time.monotonic()
            stale = is_payload_stale(payload, max_age_s=args.max_state_age)
            if stale:
                stable_event, state_duration_s = stable_filter.update(
                    "sensor_degraded",
                    now=now,
                    normal_debounce_s=args.normal_debounce,
                    active_debounce_s=args.active_debounce,
                )
                state_msg = stale_state_message(args, timestamp_ms=timestamp_ms)
                state_msg["state_duration_s"] = state_duration_s
                telemetry_msg = {
                    "schema_version": "1.0",
                    "device_id": args.device_id,
                    "timestamp_ms": timestamp_ms,
                    "unavailable": True,
                    "reason": "dashboard_state.json stale",
                }
            else:
                raw_event = event_name(payload)
                stable_event, state_duration_s = stable_filter.update(
                    raw_event,
                    now=now,
                    normal_debounce_s=args.normal_debounce,
                    active_debounce_s=args.active_debounce,
                )
                publish_payload = stabilized_payload(payload, stable_event)
                state_msg = build_state_message(publish_payload, state_duration_s=state_duration_s, timestamp_ms=timestamp_ms)
                telemetry_msg = build_telemetry_message(publish_payload, timestamp_ms=timestamp_ms)

            current_event = str(state_msg["event"])
            body = json.dumps(state_msg, ensure_ascii=False, sort_keys=True)

            should_publish_state = body != last_body or now - last_publish_at >= args.publish_interval
            if should_publish_state:
                client.publish(state_topic, json.dumps(state_msg, ensure_ascii=False), qos=1, retain=True)
                client.publish(telemetry_topic, json.dumps(telemetry_msg, ensure_ascii=False), qos=0, retain=False)
                last_body = body
                last_publish_at = now
                print(
                    "MQTT state="
                    f"{state_msg['event']} motion={state_msg['motion']} "
                    f"presence={state_msg['presence']} radar={state_msg['radar_presence']} "
                    f"score={state_msg['activity_score']} source={state_msg['source']}"
                )

            if current_event != last_event:
                seq += 1
                event_msg = build_event_message(state_msg, previous_event=last_event, seq=seq)
                client.publish(event_topic, json.dumps(event_msg, ensure_ascii=False), qos=1, retain=False)
                print(
                    f"MQTT event={event_msg['event']} previous={event_msg['previous_event']} "
                    f"notify={event_msg['requires_notification']}"
                )
                if args.alert_url and event_msg["requires_notification"]:
                    post_event(args.alert_url, event_msg)
                last_event = current_event

            time.sleep(args.poll_interval)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0
    finally:
        final_timestamp_ms = now_ms()
        offline["timestamp_ms"] = final_timestamp_ms
        client.publish(
            state_topic,
            json.dumps(stale_state_message(args, timestamp_ms=final_timestamp_ms), ensure_ascii=False),
            qos=1,
            retain=True,
        )
        client.publish(status_topic, json.dumps(offline, ensure_ascii=False), qos=1, retain=True)
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
