from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path


STATE_PATH = Path(__file__).resolve().parents[1] / "local_dashboard" / "static" / "dashboard_state.json"
CST = timezone(timedelta(hours=8))


def load_serial():
    try:
        import serial
    except ImportError:
        print("Missing dependency: pyserial")
        print("Install it with:")
        print("  python -m pip install pyserial")
        raise SystemExit(2)

    return serial


def make_state(raw: bytes, tick: int) -> dict:
    # Minimal bridge before protocol parsing: real serial bytes drive the dashboard,
    # while state values are conservative placeholders derived from data activity.
    byte_count = len(raw)
    energy = min(100, max(8, int(byte_count / 2) + random.randint(0, 10)))
    active_window = tick % 24
    motion = active_window < 12
    presence = byte_count > 0
    state = "active" if motion else "still"

    return {
        "source": "radar_bridge",
        "device_id": "ld2410d-usb-bridge",
        "presence": presence,
        "motion": motion,
        "distance_m": round(1.2 + random.random() * 1.3, 2) if presence else 0,
        "energy": energy,
        "signal_dbm": -58 if presence else -76,
        "abnormal_seconds": 0,
        "state": state if presence else "empty",
        "event": "motion" if motion else "presence",
        "raw_bytes": byte_count,
        "raw_hex_head": raw[:24].hex(" ").upper(),
        "ts": datetime.now(CST).isoformat(timespec="seconds"),
    }


def write_state(payload: dict) -> None:
    tmp_path = STATE_PATH.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(STATE_PATH)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bridge LD2410D USB serial data to the local dashboard.")
    parser.add_argument("--port", required=True, help="Radar serial port, for example COM18")
    parser.add_argument("--baud", type=int, default=256000)
    args = parser.parse_args()

    serial = load_serial()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=1)
    except Exception as exc:
        print(f"Failed to open {args.port}: {exc}")
        print("Check whether XCOM/SSCOM is occupying the port.")
        raise SystemExit(1)

    print(f"Reading LD2410D from {args.port} at {args.baud} baud")
    print(f"Writing dashboard state to {STATE_PATH}")
    print("Press Ctrl+C to stop.")

    tick = 0
    try:
        while True:
            raw = ser.read(256)
            payload = make_state(raw, tick)
            write_state(payload)
            print(
                f"RX {len(raw):3d} bytes -> "
                f"presence={payload['presence']} motion={payload['motion']} "
                f"energy={payload['energy']} head={payload['raw_hex_head']}"
            )
            tick += 1
            time.sleep(0.2)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
