from __future__ import annotations

import argparse
import base64
import json
import math
import queue
import re
import statistics
import os
import sys
import threading
import time
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path


STATE_PATH = Path(__file__).resolve().parents[1] / "local_dashboard" / "static" / "dashboard_state.json"
VOICE_CAPTURE_DIR = Path(__file__).resolve().parents[2] / "voice_captures"
OFFICIAL_TRAIN_LOG_PATH = (
    Path(__file__).resolve().parents[2]
    / "esp_projects"
    / "esp-csi"
    / "examples"
    / "esp-radar"
    / "console_test"
    / "tools"
    / "log"
    / "log_data.txt"
)
CST = timezone(timedelta(hours=8))
CALIBRATION_SECONDS = 30
CALIBRATION_DELAY_SECONDS = 10
WINDOW_SECONDS = 8
SAMPLES_PER_SECOND = 5
MIN_BASELINE_STD = 0.0008
PRESENCE_Z = 0.8
ACTIVE_Z = 1.7
ACTIVE_INSTANT_Z = 2.1
ACTIVE_STD_Z = 1.7
STABLE_SECONDS = 1
ZSCORE_ACTIVITY_SCALE = 30.0
TRAIN_THRESHOLD_PATTERN = re.compile(
    r"wander_th\s*=\s*([+\-0-9.eE]+)\s*,\s*jitter_th\s*=\s*([+\-0-9.eE]+)"
)
TRAIN_RESULT_PATTERN = re.compile(
    r"RADAR_DADA,0,0,0,([+\-0-9.eE]+),0,0,([+\-0-9.eE]+),0"
)


def load_serial():
    try:
        import serial
    except ImportError:
        print("Missing dependency: pyserial")
        print("Install it with:")
        print("  python -m pip install pyserial")
        raise SystemExit(2)

    return serial


def send_serial_command(ser, command: str) -> bool:
    try:
        ser.write((command + "\n").encode("utf-8"))
        ser.flush()
    except Exception as exc:
        print(f"Failed to send serial command: {command}")
        print(f"Reason: {exc}")
        print("Close ESP_CSI_TOOL, idf.py monitor, XCOM, or any program using the same COM port.")
        print("If the official visualization tool has just configured/trained the board, rerun with --skip-device-config.")
        return False

    print(f"  {command}")
    return True


def load_official_training(path: Path) -> dict:
    try:
        body = path.read_text(encoding="utf-8", errors="ignore")
    except OSError as exc:
        raise ValueError(f"cannot read training log: {exc}") from exc

    matches = list(TRAIN_THRESHOLD_PATTERN.finditer(body))
    if matches:
        match = matches[-1]
    else:
        fallback_matches = list(TRAIN_RESULT_PATTERN.finditer(body))
        if not fallback_matches:
            raise ValueError("no completed radar training result was found")
        match = fallback_matches[-1]

    someone_threshold = parse_float(match.group(1), -1.0)
    move_threshold = parse_float(match.group(2), -1.0)
    if (
        not math.isfinite(someone_threshold)
        or not math.isfinite(move_threshold)
        or someone_threshold <= 0
        or move_threshold <= 0
    ):
        raise ValueError(
            f"invalid training thresholds: someone={someone_threshold}, move={move_threshold}"
        )

    return {
        "someone_threshold": someone_threshold,
        "move_threshold": move_threshold,
        "source_path": str(path),
        "source_mtime": datetime.fromtimestamp(path.stat().st_mtime, CST).isoformat(timespec="seconds"),
    }


def official_restore_commands(args, training: dict) -> list[str]:
    return [
        f"radar --csi_output_type {args.csi_output_type} --csi_output_format base64",
        (
            f"radar --predict_someone_threshold {training['someone_threshold']:.6f} "
            f"--predict_move_threshold {training['move_threshold']:.6f} "
            f"--predict_someone_sensitivity {args.predict_someone_sensitivity:.2f} "
            f"--predict_move_sensitivity {args.predict_move_sensitivity:.2f}"
        ),
        (
            f"radar --predict_buff_size {args.predict_buff_size} "
            f"--predict_outliers_number {args.predict_outliers_number}"
        ),
    ]


def wait_for_restored_threshold(ser, expected_display_threshold: float, timeout_seconds: float = 8.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    last_threshold = None

    while time.monotonic() < deadline:
        raw_line = ser.readline()
        if not raw_line:
            continue
        line = raw_line.decode("utf-8", errors="ignore").strip()
        if "RADAR_DADA" not in line:
            continue

        start = line.find("RADAR_DADA")
        parts = [part.strip() for part in line[start:].split(",")]
        if len(parts) < 11:
            continue

        last_threshold = parse_float(parts[5], 0.0)
        tolerance = max(0.000001, expected_display_threshold * 0.02)
        if last_threshold > 0 and abs(last_threshold - expected_display_threshold) <= tolerance:
            print(f"Verified restored official someone threshold: {last_threshold:.6f}")
            return True

    print("Official training restore verification failed.")
    print(f"Expected displayed someone threshold: {expected_display_threshold:.6f}")
    print(f"Last displayed someone threshold: {last_threshold}")
    return False


def parse_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_int(value: str, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def motion_level(jitter: float, move_threshold: float, motion: bool) -> str:
    if not motion:
        return "low"

    if move_threshold <= 0:
        return "medium"

    ratio = jitter / move_threshold
    if ratio >= 1.8:
        return "high"
    if ratio >= 1.1:
        return "medium"
    return "low"


def energy_from_features(wander: float, jitter: float, presence: bool, motion: bool) -> int:
    if not presence and not motion:
        return 8

    value = int((wander * 45) + (jitter * 55))
    if motion:
        value += 28
    elif presence:
        value += 16

    return max(8, min(100, value))


def percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * percent / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower)


def robust_noise(values: list[float], median: float) -> float:
    deviations = [abs(value - median) for value in values]
    mad_noise = statistics.median(deviations) * 1.4826 if deviations else 0.0
    iqr_noise = (percentile(values, 75) - percentile(values, 25)) / 1.349 if len(values) > 3 else 0.0
    return max(MIN_BASELINE_STD, mad_noise, iqr_noise)


def activity_score_from_z(adaptive: dict | None, fallback: int = 0, scale: float = ZSCORE_ACTIVITY_SCALE) -> int:
    if not adaptive or not adaptive.get("baseline_ready"):
        return fallback

    # mean_z is the stable signal; instant/peak/std keep fast movement from
    # being diluted too much by the sliding window. The final mapping is still
    # intentionally simple: z-score * scale, capped at 100.
    mean_z = parse_float(adaptive.get("mean_z"), 0.0)
    instant_z = parse_float(adaptive.get("instant_z"), 0.0)
    peak_z = parse_float(adaptive.get("peak_z"), 0.0)
    std_z = parse_float(adaptive.get("std_z"), 0.0)
    score_z = max(mean_z, instant_z * 0.70, peak_z * 0.50, std_z * 0.50)
    return int(round(min(100.0, max(0.0, score_z * scale))))


class AdaptiveCsiClassifier:
    def __init__(
        self,
        *,
        calibration_delay_seconds: int = CALIBRATION_DELAY_SECONDS,
        calibration_seconds: int = CALIBRATION_SECONDS,
        window_seconds: int = WINDOW_SECONDS,
        samples_per_second: int = SAMPLES_PER_SECOND,
    ) -> None:
        self.delay_samples = max(0, calibration_delay_seconds * samples_per_second)
        self.calibration_samples = max(10, calibration_seconds * samples_per_second)
        self.window_samples = max(5, window_seconds * samples_per_second)
        self.delay_count = 0
        self.baseline_values: list[float] = []
        self.window_values: list[float] = []
        self.baseline_ready = False
        self.baseline_jitter = 0.0
        self.baseline_std = MIN_BASELINE_STD
        self.candidate_state = "calibrating"
        self.stable_state = "calibrating"
        self.candidate_count = 0

    def update(self, jitter: float) -> dict:
        if not self.baseline_ready and self.delay_count < self.delay_samples:
            self.delay_count += 1
            progress = self.delay_count / self.delay_samples if self.delay_samples else 1.0
            return {
                "calibration_status": "calibrating",
                "baseline_ready": False,
                "calibration_progress": 0.0,
                "calibration_phase": "leaving_area",
                "leave_progress": round(progress, 3),
                "baseline_jitter": None,
                "baseline_std": None,
                "relative_activity": 0,
                "window_mean": None,
                "window_std": None,
                "window_peak": None,
                "instant_z": None,
                "mean_z": None,
                "peak_z": None,
                "std_z": None,
                "state": "calibrating",
                "presence": None,
                "motion": None,
                "motion_level": "calibrating",
                "event": "calibration",
            }

        if not self.baseline_ready:
            self.baseline_values.append(jitter)
            if len(self.baseline_values) >= self.calibration_samples:
                self.baseline_jitter = statistics.median(self.baseline_values)
                self.baseline_std = robust_noise(self.baseline_values, self.baseline_jitter)
                self.baseline_ready = True
                self.stable_state = "empty"
                self.candidate_state = "empty"
                self.candidate_count = 0

            progress = min(1.0, len(self.baseline_values) / self.calibration_samples)
            return {
                "calibration_status": "calibrating",
                "baseline_ready": False,
                "calibration_progress": round(progress, 3),
                "calibration_phase": "baseline",
                "leave_progress": 1.0,
                "baseline_jitter": None,
                "baseline_std": None,
                "relative_activity": 0,
                "window_mean": None,
                "window_std": None,
                "window_peak": None,
                "instant_z": None,
                "mean_z": None,
                "peak_z": None,
                "std_z": None,
                "state": "calibrating",
                "presence": None,
                "motion": None,
                "motion_level": "calibrating",
                "event": "calibration",
            }

        self.window_values.append(jitter)
        self.window_values = self.window_values[-self.window_samples :]
        window_mean = statistics.fmean(self.window_values)
        window_std = statistics.pstdev(self.window_values) if len(self.window_values) > 1 else 0.0
        window_peak = max(self.window_values)
        instant_z = max(0.0, (jitter - self.baseline_jitter) / self.baseline_std)
        mean_z = max(0.0, (window_mean - self.baseline_jitter) / self.baseline_std)
        peak_z = max(0.0, (window_peak - self.baseline_jitter) / self.baseline_std)
        std_z = window_std / self.baseline_std

        if mean_z >= ACTIVE_Z or instant_z >= ACTIVE_INSTANT_Z or (mean_z >= PRESENCE_Z and std_z >= ACTIVE_STD_Z):
            candidate = "active"
        elif mean_z >= PRESENCE_Z:
            candidate = "still"
        else:
            candidate = "empty"

        if candidate == self.candidate_state:
            self.candidate_count += 1
        else:
            self.candidate_state = candidate
            self.candidate_count = 1

        if self.candidate_count >= STABLE_SECONDS * SAMPLES_PER_SECOND:
            self.stable_state = candidate

        relative_activity = activity_score_from_z(
            {
                "baseline_ready": True,
                "mean_z": mean_z,
                "instant_z": instant_z,
                "peak_z": peak_z,
                "std_z": std_z,
            }
        )
        motion_level = "high" if relative_activity >= 70 else "medium" if relative_activity >= 35 else "low"
        presence = self.stable_state in {"still", "active"}
        motion = self.stable_state == "active"

        return {
            "calibration_status": "ready",
            "baseline_ready": True,
            "calibration_progress": 1.0,
            "calibration_phase": "ready",
            "leave_progress": 1.0,
            "baseline_jitter": self.baseline_jitter,
            "baseline_std": self.baseline_std,
            "relative_activity": relative_activity,
            "window_mean": window_mean,
            "window_std": window_std,
            "window_peak": window_peak,
            "instant_z": instant_z,
            "mean_z": mean_z,
            "peak_z": peak_z,
            "std_z": std_z,
            "state": self.stable_state,
            "presence": presence,
            "motion": motion,
            "motion_level": motion_level,
            "event": "motion" if motion else "presence",
        }


class Ld2410dState:
    def __init__(self) -> None:
        self.raw_presence: bool | None = None
        self.presence: bool | None = None
        self.timestamp: str | None = None
        self.updated_monotonic: float | None = None
        self.distance_m: float | None = None
        self.source: str | None = None

    def update(
        self,
        raw_presence: bool,
        timestamp: str | None = None,
        *,
        distance_m: float | None = None,
        source: str | None = None,
    ) -> None:
        self.raw_presence = raw_presence
        self.presence = raw_presence
        self.timestamp = timestamp
        self.updated_monotonic = time.monotonic()
        self.distance_m = distance_m
        self.source = source

    def snapshot(self) -> tuple[bool | None, bool | None, str | None, float | None, float | None, str | None]:
        return (
            self.raw_presence,
            self.presence,
            self.timestamp,
            self.updated_monotonic,
            self.distance_m,
            self.source,
        )


def parse_ld2410d_out(line: str) -> tuple[str | None, bool] | None:
    if "LD2410D_OUT" not in line:
        return None

    start = line.find("LD2410D_OUT")
    parts = [part.strip() for part in line[start:].split(",")]
    if len(parts) < 3:
        return None

    return parts[1], bool(parse_int(parts[2]))


def parse_voice_line(line: str) -> str | None:
    if "VOICE_CONFIRM_WINDOW" in line:
        start = line.find("VOICE_CONFIRM_WINDOW")
        parts = [part.strip() for part in line[start:].split(",")]
        if len(parts) >= 4:
            return f"voice_confirm_window -> event={parts[2]} window={parts[3]}s"
        return line[start:]

    if "VOICE_CONFIRM" in line:
        start = line.find("VOICE_CONFIRM")
        parts = [part.strip() for part in line[start:].split(",")]
        if len(parts) >= 3:
            details = " ".join(parts[3:]) if len(parts) > 3 else ""
            return f"voice_confirm -> result={parts[2]} {details}".rstrip()
        return line[start:]

    return None


class VoiceAudioAssembler:
    def __init__(self, capture_dir: Path):
        self.capture_dir = capture_dir
        self.active = False
        self.sample_rate = 16000
        self.bits = 16
        self.channels = "mono"
        self.expected_samples = 0
        self.timestamp = ""
        self.chunks = bytearray()
        self.chunk_count = 0

    def handle_line(self, line: str) -> tuple[bool, str | None]:
        if "VOICE_AUDIO_BEGIN" in line:
            start = line.find("VOICE_AUDIO_BEGIN")
            parts = [part.strip() for part in line[start:].split(",")]
            if len(parts) < 6:
                self.active = False
                return True, line[start:]

            self.timestamp = parts[1]
            self.sample_rate = parse_int(parts[2]) or 16000
            self.bits = parse_int(parts[3]) or 16
            self.channels = parts[4] or "mono"
            self.expected_samples = parse_int(parts[5])
            self.chunks = bytearray()
            self.chunk_count = 0
            self.active = True
            return (
                True,
                f"voice_audio_begin -> {self.sample_rate}Hz {self.bits}bit {self.channels} samples={self.expected_samples}",
            )

        if "VOICE_AUDIO_CHUNK" in line:
            start = line.find("VOICE_AUDIO_CHUNK")
            parts = [part.strip() for part in line[start:].split(",", 2)]
            if len(parts) < 3:
                return True, line[start:]
            if not self.active:
                return True, None

            try:
                self.chunks.extend(base64.b64decode(parts[2], validate=False))
                self.chunk_count += 1
            except Exception as exc:
                self.active = False
                return True, f"voice_audio_error -> base64 decode failed: {exc}"
            return True, None

        if "VOICE_AUDIO_END" in line:
            start = line.find("VOICE_AUDIO_END")
            parts = [part.strip() for part in line[start:].split(",")]
            if not self.active:
                return True, line[start:]

            if len(parts) >= 3:
                self.expected_samples = parse_int(parts[2]) or self.expected_samples

            try:
                path = self._save_wav()
            except Exception as exc:
                self.active = False
                return True, f"voice_audio_error -> save failed: {exc}"

            actual_samples = len(self.chunks) // max(1, self.bits // 8)
            self.active = False
            return True, f"voice_audio_saved -> {path} samples={actual_samples} chunks={self.chunk_count} bytes={len(self.chunks)}"

        if "VOICE_AUDIO_EMPTY" in line or "VOICE_AUDIO_ERROR" in line:
            start = line.find("VOICE_AUDIO")
            self.active = False
            return True, line[start:]

        return False, None

    def _save_wav(self) -> Path:
        self.capture_dir.mkdir(parents=True, exist_ok=True)
        safe_stamp = datetime.now(CST).strftime("%Y%m%d_%H%M%S")
        if self.timestamp:
            safe_stamp = f"{safe_stamp}_{self.timestamp}"
        path = self.capture_dir / f"capture_{safe_stamp}.wav"

        channels = 1 if self.channels.lower() == "mono" else 2
        sample_width = max(1, self.bits // 8)
        with wave.open(str(path), "wb") as wav_file:
            wav_file.setnchannels(channels)
            wav_file.setsampwidth(sample_width)
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(bytes(self.chunks))

        return path


def state_from_project_state(line: str) -> dict | None:
    if "PROJECT_STATE" not in line:
        return None

    start = line.find("PROJECT_STATE")
    parts = [part.strip() for part in line[start:].split(",")]

    if len(parts) < 17:
        return None

    seq = parse_int(parts[1])
    timestamp = parts[2]
    csi_presence = bool(parse_int(parts[3]))
    csi_motion = bool(parse_int(parts[4]))
    radar_presence = bool(parse_int(parts[5]))
    fused_presence = bool(parse_int(parts[6]))
    fused_motion = bool(parse_int(parts[7]))
    state = parts[8] or ("active" if fused_motion else "still" if fused_presence else "empty")
    fused_event = parts[9] or state
    activity_score = max(0, min(100, parse_int(parts[10])))
    motion_level_value = parts[11] or ("medium" if fused_motion else "low")
    wander = parse_float(parts[12])
    jitter = parse_float(parts[13])
    someone_threshold = parse_float(parts[14])
    move_threshold = parse_float(parts[15])
    radar_assist_active = bool(parse_int(parts[16]))
    care_event = parts[17] if len(parts) >= 18 else ""
    state_duration_s = parse_int(parts[18]) if len(parts) >= 19 else None
    strong_activity_seen = bool(parse_int(parts[19])) if len(parts) >= 20 else False
    requires_notification = bool(parse_int(parts[20])) if len(parts) >= 21 else False
    alert_events = {"fall_candidate", "sedentary_candidate", "long_still"}
    effective_event = care_event or fused_event
    csi_state = "ACTIVE" if fused_presence or fused_motion else "INACTIVE"

    return {
        "source": "c5_project_state",
        "device_id": "esp32c5-csi-demo",
        "presence": fused_presence,
        "motion": fused_motion,
        "csi_state": csi_state,
        "csi_presence": csi_presence,
        "csi_motion": csi_motion,
        "csi_project_presence": csi_presence,
        "csi_project_motion": csi_motion,
        "csi_motion_unconfirmed": bool(csi_motion and not csi_presence and not radar_presence),
        "motion_level": motion_level_value,
        "fused_presence": fused_presence,
        "fused_motion": fused_motion,
        "fused_event": effective_event,
        "base_event": fused_event,
        "care_event": care_event or None,
        "state_duration_s": state_duration_s,
        "strong_activity_seen": strong_activity_seen,
        "requires_notification": requires_notification or effective_event in alert_events,
        "calibration_status": "device",
        "baseline_ready": False,
        "calibration_progress": 0.0,
        "calibration_phase": "device",
        "leave_progress": 1.0,
        "radar_presence": radar_presence,
        "radar_raw_presence": radar_presence,
        "radar_last_ts": timestamp,
        "radar_age_seconds": 0.0,
        "radar_assist_active": radar_assist_active,
        "radar_source": "gpio",
        "radar_gpio_presence": radar_presence,
        "radar_gpio_raw_presence": radar_presence,
        "radar_gpio_last_ts": timestamp,
        "radar_gpio_age_seconds": 0.0,
        "radar_motion": None,
        "radar_distance_m": None,
        "distance_m": 0,
        "classification_mode": "c5_project",
        "official_assist": "device",
        "ld2410d_assist": "active" if radar_assist_active else "standby",
        "energy": activity_score,
        "activity_score": activity_score,
        "signal_dbm": -58 if fused_presence or fused_motion else -74,
        "abnormal_seconds": state_duration_s if effective_event in alert_events and state_duration_s is not None else 0,
        "state": state,
        "event": effective_event if effective_event in alert_events else "motion" if fused_motion else "presence" if fused_presence else "empty",
        "raw_bytes": len(line.encode("utf-8", errors="ignore")),
        "raw_hex_head": "",
        "radar": {
            "seq": seq,
            "timestamp": timestamp,
            "wander": wander,
            "wander_average": None,
            "someone_threshold": someone_threshold,
            "jitter": jitter,
            "jitter_median": None,
            "move_threshold": move_threshold,
            "official_presence": csi_presence,
            "official_motion": csi_motion,
            "ld2410d_raw_presence": radar_presence,
            "ld2410d_presence": radar_presence,
            "ld2410d_source": "gpio",
            "ld2410d_distance_m": None,
            "ld2410d_timestamp": timestamp,
            "ld2410d_age_seconds": 0.0,
            "ld2410d_assist_active": radar_assist_active,
            "ld2410d_gpio_raw_presence": radar_presence,
            "ld2410d_gpio_presence": radar_presence,
            "ld2410d_gpio_timestamp": timestamp,
            "ld2410d_gpio_age_seconds": 0.0,
        },
        "adaptive": {
            "baseline_jitter": None,
            "baseline_std": None,
            "window_mean": None,
            "window_std": None,
            "window_peak": None,
            "instant_z": None,
            "mean_z": None,
            "peak_z": None,
            "std_z": None,
            "activity_score_scale": None,
        },
        "ts": datetime.now(CST).isoformat(timespec="seconds"),
    }


def state_from_radar(
    line: str,
    classifier: AdaptiveCsiClassifier | None = None,
    ld2410d_state: Ld2410dState | None = None,
    ld2410d_gpio_state: Ld2410dState | None = None,
    *,
    classification_mode: str = "adaptive",
    zscore_activity_scale: float = ZSCORE_ACTIVITY_SCALE,
    ld2410d_out_active_low: bool = False,
) -> dict | None:
    if "RADAR_DADA" not in line:
        return None

    start = line.find("RADAR_DADA")
    parts = [part.strip() for part in line[start:].split(",")]

    if len(parts) < 11:
        return None

    seq = parse_int(parts[1])
    timestamp = parts[2]
    wander = parse_float(parts[3])
    wander_average = parse_float(parts[4])
    someone_threshold = parse_float(parts[5])
    presence = bool(parse_int(parts[6]))
    jitter = parse_float(parts[7])
    jitter_median = parse_float(parts[8])
    move_threshold = parse_float(parts[9])
    motion = bool(parse_int(parts[10]))
    if len(parts) >= 12 and ld2410d_gpio_state is not None:
        raw_ld2410d_presence = bool(parse_int(parts[11]))
        if ld2410d_out_active_low:
            raw_ld2410d_presence = not raw_ld2410d_presence
        ld2410d_gpio_state.update(raw_ld2410d_presence, timestamp, source="gpio")

    if ld2410d_state is not None:
        (
            ld2410d_raw_presence,
            ld2410d_presence,
            ld2410d_timestamp,
            ld2410d_updated_monotonic,
            ld2410d_distance_m,
            ld2410d_source,
        ) = ld2410d_state.snapshot()
        ld2410d_age_seconds = (
            time.monotonic() - ld2410d_updated_monotonic
            if ld2410d_updated_monotonic is not None
            else None
        )
    else:
        ld2410d_raw_presence = None
        ld2410d_presence = None
        ld2410d_timestamp = None
        ld2410d_updated_monotonic = None
        ld2410d_distance_m = None
        ld2410d_source = None
        ld2410d_age_seconds = None

    if ld2410d_gpio_state is not None:
        (
            ld2410d_gpio_raw_presence,
            ld2410d_gpio_presence,
            ld2410d_gpio_timestamp,
            ld2410d_gpio_updated_monotonic,
            _,
            _,
        ) = ld2410d_gpio_state.snapshot()
        ld2410d_gpio_age_seconds = (
            time.monotonic() - ld2410d_gpio_updated_monotonic
            if ld2410d_gpio_updated_monotonic is not None
            else None
        )
    else:
        ld2410d_gpio_raw_presence = None
        ld2410d_gpio_presence = None
        ld2410d_gpio_timestamp = None
        ld2410d_gpio_age_seconds = None

    adaptive = classifier.update(jitter) if classifier else None
    fallback_energy = energy_from_features(wander, jitter, presence or motion, motion)
    activity_score = activity_score_from_z(adaptive, fallback=fallback_energy, scale=zscore_activity_scale)

    if classification_mode == "adaptive":
        project_presence = bool(adaptive["presence"]) if adaptive and adaptive["presence"] is not None else presence or motion
        project_motion = bool(adaptive["motion"]) if adaptive and adaptive["motion"] is not None else motion
        level = str(adaptive["motion_level"]) if adaptive else motion_level(jitter, move_threshold, motion)
        official_assist = "disabled"
    elif classification_mode == "official":
        # Match the Espressif visualization tool: it displays the status bits
        # already produced by esp-radar in RADAR_DADA. Project-side z-score,
        # windows, or hold logic must not change presence/motion in this mode.
        project_presence = presence
        project_motion = motion
        level = motion_level(jitter, move_threshold, motion)
        activity_score = fallback_energy
        official_assist = "passthrough"
    else:
        # official-score keeps the same direct status bits as official mode.
        # The adaptive classifier is allowed to change activity_score only.
        project_presence = presence
        project_motion = motion
        level = "high" if activity_score >= 70 else "medium" if activity_score >= 35 else motion_level(jitter, move_threshold, motion)
        official_assist = "score_only"

    csi_final_presence = bool(project_presence)
    csi_final_motion = bool(project_motion)
    ld2410d_assist_active = bool(
        ld2410d_presence
        and not csi_final_presence
        and not csi_final_motion
    )

    # CSI remains the primary activity source. Its motion and presence bits
    # use separate official thresholds, so motion may briefly be true while
    # presence is false. Motion still means active; LD2410D only fills the
    # no-motion/no-presence gap as a static-person confirmation.
    fused_presence = bool(csi_final_presence or csi_final_motion or ld2410d_presence)
    fused_motion = csi_final_motion
    csi_motion_unconfirmed = bool(csi_final_motion and not csi_final_presence and not ld2410d_presence)
    csi_state = "ACTIVE" if fused_presence or fused_motion else "INACTIVE"
    if adaptive and adaptive["state"] == "calibrating" and classification_mode == "adaptive":
        fused_event = "calibrating"
    elif adaptive and classification_mode == "adaptive":
        fused_event = adaptive["state"]
    elif fused_motion:
        fused_event = "active"
    elif csi_final_presence:
        fused_event = "still"
    elif ld2410d_assist_active:
        fused_event = "static_by_ld2410d"
    else:
        fused_event = "empty"

    if adaptive and adaptive["state"] == "calibrating" and classification_mode == "adaptive":
        state = "calibrating"
        event = "calibration"
    elif adaptive and classification_mode == "adaptive":
        state = str(adaptive["state"])
        event = str(adaptive["event"])
    else:
        state = "active" if fused_motion else "still" if fused_presence else "empty"
        event = "motion" if fused_motion else "presence" if fused_presence else "empty"

    return {
        "source": "csi_bridge",
        "device_id": "esp32c5-csi-demo",
        "presence": fused_presence,
        "motion": fused_motion,
        "csi_state": csi_state,
        "csi_presence": presence,
        "csi_motion": motion,
        "csi_project_presence": csi_final_presence,
        "csi_project_motion": csi_final_motion,
        "csi_motion_unconfirmed": csi_motion_unconfirmed,
        "motion_level": level,
        "fused_presence": fused_presence,
        "fused_motion": fused_motion,
        "fused_event": fused_event,
        "calibration_status": adaptive["calibration_status"] if adaptive else "disabled",
        "baseline_ready": adaptive["baseline_ready"] if adaptive else False,
        "calibration_progress": adaptive["calibration_progress"] if adaptive else 0.0,
        "calibration_phase": adaptive["calibration_phase"] if adaptive else "disabled",
        "leave_progress": adaptive["leave_progress"] if adaptive else 1.0,
        "radar_presence": ld2410d_presence,
        "radar_raw_presence": ld2410d_raw_presence,
        "radar_last_ts": ld2410d_timestamp,
        "radar_age_seconds": round(ld2410d_age_seconds, 3) if ld2410d_age_seconds is not None else None,
        "radar_assist_active": ld2410d_assist_active,
        "radar_source": ld2410d_source,
        "radar_gpio_presence": ld2410d_gpio_presence,
        "radar_gpio_raw_presence": ld2410d_gpio_raw_presence,
        "radar_gpio_last_ts": ld2410d_gpio_timestamp,
        "radar_gpio_age_seconds": round(ld2410d_gpio_age_seconds, 3) if ld2410d_gpio_age_seconds is not None else None,
        "radar_motion": None,
        "radar_distance_m": ld2410d_distance_m,
        "distance_m": ld2410d_distance_m or 0,
        "classification_mode": classification_mode,
        "official_assist": official_assist,
        "ld2410d_assist": "active" if ld2410d_assist_active else "standby" if ld2410d_presence is not None else "unavailable",
        "energy": activity_score,
        "activity_score": activity_score,
        "signal_dbm": -58 if fused_presence or fused_motion else -74,
        "abnormal_seconds": 0,
        "state": state,
        "event": event,
        "raw_bytes": len(line.encode("utf-8", errors="ignore")),
        "raw_hex_head": "",
        "radar": {
            "seq": seq,
            "timestamp": timestamp,
            "wander": wander,
            "wander_average": wander_average,
            "someone_threshold": someone_threshold,
            "jitter": jitter,
            "jitter_median": jitter_median,
            "move_threshold": move_threshold,
            "official_presence": presence,
            "official_motion": motion,
            "ld2410d_raw_presence": ld2410d_raw_presence,
            "ld2410d_presence": ld2410d_presence,
            "ld2410d_source": ld2410d_source,
            "ld2410d_distance_m": ld2410d_distance_m,
            "ld2410d_timestamp": ld2410d_timestamp,
            "ld2410d_age_seconds": round(ld2410d_age_seconds, 3) if ld2410d_age_seconds is not None else None,
            "ld2410d_assist_active": ld2410d_assist_active,
            "ld2410d_gpio_raw_presence": ld2410d_gpio_raw_presence,
            "ld2410d_gpio_presence": ld2410d_gpio_presence,
            "ld2410d_gpio_timestamp": ld2410d_gpio_timestamp,
            "ld2410d_gpio_age_seconds": round(ld2410d_gpio_age_seconds, 3) if ld2410d_gpio_age_seconds is not None else None,
        },
        "adaptive": {
            "baseline_jitter": adaptive["baseline_jitter"] if adaptive else None,
            "baseline_std": adaptive["baseline_std"] if adaptive else None,
            "window_mean": adaptive["window_mean"] if adaptive else None,
            "window_std": adaptive["window_std"] if adaptive else None,
            "window_peak": adaptive["window_peak"] if adaptive else None,
            "instant_z": adaptive["instant_z"] if adaptive else None,
            "mean_z": adaptive["mean_z"] if adaptive else None,
            "peak_z": adaptive["peak_z"] if adaptive else None,
            "std_z": adaptive["std_z"] if adaptive else None,
            "activity_score_scale": zscore_activity_scale,
        },
        "ts": datetime.now(CST).isoformat(timespec="seconds"),
    }


def write_state(payload: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp_path = STATE_PATH.with_name(f"{STATE_PATH.stem}.{os.getpid()}.tmp")

    for attempt in range(10):
        try:
            tmp_path.write_text(body, encoding="utf-8")
            os.replace(tmp_path, STATE_PATH)
            return
        except PermissionError:
            time.sleep(0.05 * (attempt + 1))

    # Windows can briefly deny replace while the browser/server is reading the
    # JSON. Direct write is a last-resort fallback so the bridge keeps running.
    STATE_PATH.write_text(body, encoding="utf-8")


def serial_reader(
    ser,
    latest_queue: queue.Queue[str],
    stop_event: threading.Event,
    ld2410d_gpio_state: Ld2410dState,
    ld2410d_out_active_low: bool,
    prefer_device_state: bool,
    voice_audio: VoiceAudioAssembler,
    device_state_hold_seconds: float = 2.0,
) -> None:
    """Continuously drain serial output and keep only the newest useful line.

    This mirrors the official visualization tool's split design: one worker
    drains the serial port, while the main loop updates UI/JSON. Keeping only
    the latest useful status prevents old CSI_DATA/RADAR_DADA lines from
    piling up into tens of seconds of visible latency.
    """
    last_project_state_at = 0.0

    while not stop_event.is_set():
        try:
            raw_line = ser.readline()
        except Exception as exc:
            print(f"Serial read failed: {exc}")
            stop_event.set()
            return

        if not raw_line:
            continue

        line = raw_line.decode("utf-8", errors="ignore").strip()
        audio_consumed, audio_message = voice_audio.handle_line(line)
        if audio_consumed:
            if audio_message:
                print(audio_message)
            continue

        voice_message = parse_voice_line(line)
        if voice_message is not None:
            print(voice_message)
            continue

        ld2410d_sample = parse_ld2410d_out(line)
        if ld2410d_sample is not None:
            ld2410d_timestamp, ld2410d_raw_presence = ld2410d_sample
            if ld2410d_out_active_low:
                ld2410d_raw_presence = not ld2410d_raw_presence
            ld2410d_gpio_state.update(ld2410d_raw_presence, ld2410d_timestamp, source="gpio")
            continue

        has_project_state = "PROJECT_STATE" in line
        has_radar_data = "RADAR_DADA" in line
        if not has_project_state and not has_radar_data:
            continue

        now = time.monotonic()
        if has_project_state:
            last_project_state_at = now
        elif (
            prefer_device_state
            and last_project_state_at > 0
            and now - last_project_state_at <= device_state_hold_seconds
        ):
            continue

        while not latest_queue.empty():
            try:
                latest_queue.get_nowait()
            except queue.Empty:
                break

        try:
            latest_queue.put_nowait(line)
        except queue.Full:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Bridge ESP32-C5 esp-radar serial output to the local dashboard.")
    parser.add_argument("--port", required=True, help="ESP32-C5 serial port, for example COM17")
    parser.add_argument("--baud", type=int, default=2000000)
    parser.add_argument("--radar-port", help="Deprecated. Formal contest mode reads LD2410D through ESP32-C5 GPIO4, not a PC UART port.")
    parser.add_argument("--radar-baud", type=int, default=115200)
    parser.add_argument(
        "--classification-mode",
        choices=("adaptive", "official", "official-score"),
        default="adaptive",
        help="official passthrough matches Espressif GUI status bits; official-score adds z-score activity_score only; adaptive uses project-side baseline classification.",
    )
    parser.add_argument("--calibration-delay", type=int, default=CALIBRATION_DELAY_SECONDS, help="Seconds to wait before collecting the empty-room baseline.")
    parser.add_argument("--calibration-seconds", type=int, default=CALIBRATION_SECONDS, help="Seconds of empty-room data used for the adaptive baseline.")
    parser.add_argument("--zscore-activity-scale", type=float, default=ZSCORE_ACTIVITY_SCALE, help="Map adaptive z-score to activity_score with this multiplier.")
    parser.add_argument("--csi-output-type", default="LLTF", help="CSI output type sent to esp-radar, matching the official visualization tool.")
    parser.add_argument("--predict-someone-sensitivity", type=float, default=0.20)
    parser.add_argument("--predict-move-sensitivity", type=float, default=0.20)
    parser.add_argument("--predict-buff-size", type=int, default=5)
    parser.add_argument("--predict-outliers-number", type=int, default=2)
    parser.add_argument(
        "--official-training-log",
        type=Path,
        default=OFFICIAL_TRAIN_LOG_PATH,
        help="Official ESP_CSI_TOOL log used to restore the latest completed empty-room training.",
    )
    parser.add_argument(
        "--restore-official-training",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Restore and verify the latest official training thresholds from the PC log after opening the serial port. Disabled by default because ESP32-C5 now loads saved NVS training.",
    )
    parser.add_argument(
        "--save-restored-training-to-device",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="After --restore-official-training succeeds, ask ESP32-C5 to save the restored thresholds to NVS.",
    )
    parser.add_argument("--restart-device", action=argparse.BooleanOptionalAction, default=False, help="Send restart before startup config. Leave it off after training in the official visualization tool.")
    parser.add_argument("--reader-thread", action=argparse.BooleanOptionalAction, default=True, help="Drain serial output in a background thread, matching the official visualization tool architecture.")
    parser.add_argument("--print-every", type=float, default=0.2, help="Minimum seconds between PowerShell status prints when reader-thread is enabled.")
    parser.add_argument("--skip-device-config", action="store_true", help="Do not send esp-radar startup/predict commands before reading.")
    parser.add_argument("--set-csi-output-only", action="store_true", help="Only send radar --csi_output_type/format. This preserves official training thresholds and avoids CSI_DATA backlog when using NULL.")
    parser.add_argument("--prefer-device-state", action=argparse.BooleanOptionalAction, default=True, help="Prefer PROJECT_STATE computed by ESP32-C5; fall back to RADAR_DADA when unavailable.")
    parser.add_argument("--voice-capture-dir", type=Path, default=VOICE_CAPTURE_DIR, help="Directory where VOICE_AUDIO chunks from ESP32-C5 are saved as WAV files.")
    parser.add_argument("--ld2410d-out-active-low", action="store_true", help="Treat LD2410D OUT GPIO level 0 as presence. Use only if wiring/module output is active-low.")
    args = parser.parse_args()

    serial = load_serial()

    try:
        ser = serial.Serial(args.port, args.baud, timeout=1, write_timeout=1)
    except Exception as exc:
        print(f"Failed to open {args.port}: {exc}")
        print("Close ESP_CSI_TOOL, idf.py monitor, XCOM, or any program using the same COM port.")
        return 1

    print(f"Reading ESP32-C5 CSI radar output from {args.port} at {args.baud} baud")
    print(f"Writing dashboard state to {STATE_PATH}")
    print(f"Saving C5 voice captures to {args.voice_capture_dir}")
    print(f"Classification mode: {args.classification_mode}")
    print(f"Prefer C5 PROJECT_STATE: {args.prefer_device_state}")
    if args.radar_port:
        print(f"Ignoring deprecated --radar-port {args.radar_port}; contest mode uses ESP32-C5 GPIO4 OUT only.")
    print("LD2410D truth source: ESP32-C5 GPIO4 OUT")
    print(f"LD2410D OUT polarity: {'active-low' if args.ld2410d_out_active_low else 'active-high'}")
    if args.classification_mode == "adaptive":
        print(f"Leave the monitored area within {args.calibration_delay} seconds.")
        print(f"Then calibrating empty-room baseline for {args.calibration_seconds} seconds.")
        print("Keep the monitored area empty until calibration_status becomes ready.")
    elif args.classification_mode == "official-score":
        print("Using esp-radar official move/presence status as the main state.")
        print(f"Leave the monitored area within {args.calibration_delay} seconds.")
        print(f"Then calibrating empty-room baseline for {args.calibration_seconds} seconds to map z-score into activity_score.")
        print("Keep the monitored area empty until calibration_status becomes ready.")
    else:
        print("Using esp-radar official move/presence status directly, matching the visualization tool.")
        print("No project-side baseline calibration, z-score, or hold filter will change the state.")
    if args.classification_mode in {"official", "official-score"} and not args.restore_official_training:
        print("Using ESP32-C5 device-stored official training thresholds; not restoring thresholds from PC log by default.")

    official_training = None
    if args.set_csi_output_only:
        print("Sending CSI output configuration only; keeping current training thresholds/sensitivity/buffer.")
        if not send_serial_command(ser, f"radar --csi_output_type {args.csi_output_type} --csi_output_format base64"):
            return 1
        time.sleep(0.05)
        ser.reset_input_buffer()
    elif (
        args.classification_mode in {"official", "official-score"}
        and args.restore_official_training
        and not args.skip_device_config
    ):
        try:
            official_training = load_official_training(args.official_training_log)
        except ValueError as exc:
            print("Cannot safely start official mode without valid training thresholds.")
            print(f"Training log: {args.official_training_log}")
            print(f"Reason: {exc}")
            print("Run empty-room training in ESP_CSI_TOOL, close it, then start this bridge again.")
            return 2

        print("Restoring latest official empty-room training after serial open/reset:")
        print(f"  source: {official_training['source_path']}")
        print(f"  trained_at: {official_training['source_mtime']}")
        print(f"  someone_threshold: {official_training['someone_threshold']:.6f}")
        print(f"  move_threshold: {official_training['move_threshold']:.6f}")
        for command in official_restore_commands(args, official_training):
            if not send_serial_command(ser, command):
                return 1
            time.sleep(0.1)

        expected_display_threshold = (
            official_training["someone_threshold"] / args.predict_someone_sensitivity
        )
        if not wait_for_restored_threshold(ser, expected_display_threshold):
            print("Stopping instead of publishing unreliable active/empty states.")
            return 2
        if args.save_restored_training_to_device:
            print("Saving restored official training thresholds to ESP32-C5 NVS.")
            if not send_serial_command(ser, "radar --save_training"):
                return 1
            time.sleep(0.05)
        ser.reset_input_buffer()
    elif not args.skip_device_config:
        if args.restart_device:
            print("Sending restart, matching the official visualization tool.")
            if not send_serial_command(ser, "restart"):
                return 1
            time.sleep(0.3)
        else:
            print("Not sending restart; keeping the current esp-radar runtime/training state.")
        commands = [
            f"radar --csi_output_type {args.csi_output_type} --csi_output_format base64",
            (
                f"radar --predict_someone_sensitivity {args.predict_someone_sensitivity:.2f} "
                f"--predict_move_sensitivity {args.predict_move_sensitivity:.2f}"
            ),
            (
                f"radar --predict_buff_size {args.predict_buff_size} "
                f"--predict_outliers_number {args.predict_outliers_number}"
            ),
        ]
        print("Sending esp-radar startup configuration:")
        for command in commands:
            if not send_serial_command(ser, command):
                return 1
            time.sleep(0.05)
        ser.reset_input_buffer()
    elif official_training is None:
        if args.classification_mode in {"official", "official-score"} and not args.restore_official_training:
            print("Using ESP32-C5 device-stored official training thresholds; not restoring from PC log.")
        print("Skipping esp-radar startup configuration.")
    print("Waiting for PROJECT_STATE/RADAR_DADA lines. Press Ctrl+C to stop.")

    classifier = (
        AdaptiveCsiClassifier(
            calibration_delay_seconds=args.calibration_delay,
            calibration_seconds=args.calibration_seconds,
        )
        if args.classification_mode in {"adaptive", "official-score"}
        else None
    )
    ld2410d_gpio_state = Ld2410dState()
    ld2410d_state = ld2410d_gpio_state
    voice_audio = VoiceAudioAssembler(args.voice_capture_dir)

    latest_radar_queue: queue.Queue[str] | None = None
    stop_event: threading.Event | None = None
    reader_thread: threading.Thread | None = None
    if args.reader_thread:
        latest_radar_queue = queue.Queue(maxsize=1)
        stop_event = threading.Event()
        reader_thread = threading.Thread(
            target=serial_reader,
            args=(
                ser,
                latest_radar_queue,
                stop_event,
                ld2410d_gpio_state,
                args.ld2410d_out_active_low,
                args.prefer_device_state,
                voice_audio,
            ),
            daemon=True,
        )
        reader_thread.start()
        print("Low-latency reader thread enabled; processing the newest PROJECT_STATE/RADAR_DADA only.")

    last_print_at = 0.0
    try:
        while True:
            if latest_radar_queue is not None:
                try:
                    line = latest_radar_queue.get(timeout=0.2)
                except queue.Empty:
                    continue
            else:
                raw_line = ser.readline()
                if not raw_line:
                    continue
                line = raw_line.decode("utf-8", errors="ignore").strip()

            audio_consumed, audio_message = voice_audio.handle_line(line)
            if audio_consumed:
                if audio_message:
                    print(audio_message)
                continue

            voice_message = parse_voice_line(line)
            if voice_message is not None:
                print(voice_message)
                continue

            ld2410d_sample = parse_ld2410d_out(line)
            if ld2410d_sample is not None:
                ld2410d_timestamp, ld2410d_raw_presence = ld2410d_sample
                if args.ld2410d_out_active_low:
                    ld2410d_raw_presence = not ld2410d_raw_presence
                ld2410d_gpio_state.update(ld2410d_raw_presence, ld2410d_timestamp, source="gpio")
                continue

            payload = state_from_project_state(line) if args.prefer_device_state else None
            if payload is None:
                payload = state_from_radar(
                    line,
                    classifier,
                    ld2410d_state,
                    ld2410d_gpio_state,
                    classification_mode=args.classification_mode,
                    zscore_activity_scale=args.zscore_activity_scale,
                    ld2410d_out_active_low=args.ld2410d_out_active_low,
                )
            if payload is None:
                continue

            write_state(payload)
            now = time.monotonic()
            if latest_radar_queue is None or now - last_print_at >= args.print_every:
                last_print_at = now
                print(
                    f"{payload['source']} -> "
                    f"csi_presence={payload['csi_presence']} "
                    f"csi_motion={payload['csi_motion']} "
                    f"ld2410d={payload['radar_presence']} "
                    f"ld2410d_raw={payload['radar_raw_presence']} "
                    f"ld2410d_source={payload['radar_source']} "
                    f"gpio4={payload['radar_gpio_presence']} "
                    f"final_state={payload['state']} "
                    f"assist={payload['radar_assist_active']} "
                    f"event={payload['fused_event']} "
                    f"duration={payload.get('state_duration_s')}s "
                    f"motion_level={payload['motion_level']} "
                    f"energy={payload['energy']} "
                    f"calibration={payload['calibration_status']}"
                )
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0
    finally:
        if stop_event is not None:
            stop_event.set()
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
