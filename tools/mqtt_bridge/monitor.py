from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
from typing import Any


def load_mqtt():
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        print("缺少依赖：paho-mqtt")
        print("安装：python -m pip install paho-mqtt")
        raise SystemExit(2)

    return mqtt


def motion_text(value: Any) -> str:
    if value == "active":
        return "活动"
    if value == "still":
        return "静止"
    if value == "none":
        return "无人"
    if value == "unknown":
        return "未知"
    return str(value)


def event_text(value: Any) -> str:
    mapping = {
        "empty": "无人",
        "still": "有人静止",
        "active": "有人活动",
        "fall_candidate": "疑似跌倒候选",
        "long_still": "长时间静止",
        "sedentary_candidate": "久坐候选",
        "sensor_degraded": "设备未接入/数据过期",
    }
    return mapping.get(str(value), str(value))


def parse_payload(payload: bytes) -> dict[str, Any] | None:
    try:
        data = json.loads(payload.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def print_state(data: dict[str, Any]) -> None:
    now = datetime.now().strftime("%H:%M:%S")
    event = str(data.get("event", "unknown"))
    motion = data.get("motion", "unknown")
    presence = data.get("presence")
    radar = data.get("radar_presence")
    score = data.get("activity_score", 0)
    duration = data.get("state_duration_s", 0)
    reasons = ",".join(data.get("reason_codes") or [])
    print(
        f"[{now}] 状态={event_text(event)} "
        f"motion={motion_text(motion)} presence={presence} radar={radar} "
        f"score={score} duration={duration}s reasons={reasons}"
    )


def print_event(data: dict[str, Any]) -> None:
    event = str(data.get("event", "unknown"))
    if event in {"empty", "still", "active"}:
        return
    now = datetime.now().strftime("%H:%M:%S")
    notify = data.get("requires_notification")
    score = data.get("activity_score", 0)
    duration = data.get("state_duration_s", 0)
    print(f"[{now}] >>> 异常事件：{event_text(event)} notify={notify} score={score} duration={duration}s")


def print_voice(data: dict[str, Any]) -> None:
    now = datetime.now().strftime("%H:%M:%S")
    transcript = data.get("transcript") or ""
    intent = data.get("intent") or ""
    action = data.get("action") or ""
    reply = data.get("reply_text") or ""
    notify = data.get("requires_notification")
    print(
        f"[{now}] >>> 老人语音：{transcript} "
        f"intent={intent} action={action} notify={notify} reply={reply}"
    )


def make_client(mqtt, client_id: str):
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    except Exception:
        return mqtt.Client(client_id=client_id)


def main() -> int:
    parser = argparse.ArgumentParser(description="直观监视隐盾康灵 MQTT 状态/异常事件。")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default="yindun")
    parser.add_argument("--password", required=True)
    parser.add_argument("--device-id", default="esp32c5-csi-demo")
    parser.add_argument("--topic-prefix", default="yindun/v1")
    parser.add_argument("--print-unchanged", action="store_true", help="状态不变时也每秒打印。")
    args = parser.parse_args()

    mqtt = load_mqtt()
    client = make_client(mqtt, f"{args.device_id}-monitor")
    client.username_pw_set(args.username, args.password)

    base_topic = f"{args.topic_prefix}/{args.device_id}"
    state_topic = f"{base_topic}/state"
    event_topic = f"{base_topic}/event"
    voice_topic = f"{base_topic}/voice"
    last_signature: str | None = None

    def on_connect(client, userdata, flags, reason_code, properties=None):
        print(f"已连接 MQTT：{args.host}:{args.port}")
        print(f"状态 topic：{state_topic}")
        print(f"事件 topic：{event_topic}")
        print(f"语音 topic：{voice_topic}")
        client.subscribe(state_topic, qos=1)
        client.subscribe(event_topic, qos=1)
        client.subscribe(voice_topic, qos=1)

    def on_message(client, userdata, msg):
        nonlocal last_signature
        data = parse_payload(msg.payload)
        if data is None:
            return

        topic = str(msg.topic)
        if topic.endswith("/event"):
            print_event(data)
            return
        if topic.endswith("/voice"):
            print_voice(data)
            return

        signature = "|".join(
            str(data.get(key))
            for key in ("event", "motion", "presence", "radar_presence", "activity_score", "state_duration_s")
        )
        if args.print_unchanged or signature != last_signature:
            print_state(data)
            last_signature = signature

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(args.host, args.port, keepalive=30)
    client.loop_start()
    print("按 Ctrl+C 停止。")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n已停止。")
        return 0
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
