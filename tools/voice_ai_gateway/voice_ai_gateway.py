from __future__ import annotations

import argparse
import base64
import gzip
import json
import os
import re
import struct
import time
import uuid
import wave
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Iterable


CST = timezone(timedelta(hours=8))
DEFAULT_CAPTURE_DIR = Path(__file__).resolve().parents[2] / "voice_captures"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[2] / "voice_ai_results"
DOUBAO_ASR_URL = "wss://openspeech.bytedance.com/api/v3/sauc/bigmodel_async"
DOUBAO_ASR_RESOURCE_ID = "volc.seedasr.sauc.duration"
ARK_RESPONSES_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
ARK_DEFAULT_MODEL = "ep-20260725075647-5rlpq"
ARK_AUDIO_FORMAT = os.getenv("ARK_AUDIO_FORMAT", "audio_url")

_MSG_FULL_CLIENT_REQ = 0x1
_MSG_AUDIO_ONLY_REQ = 0x2
_MSG_FULL_SERVER_RESP = 0x9
_MSG_ERROR = 0xF
_FLAG_NO_SEQUENCE = 0x0
_FLAG_FINAL_NO_SEQUENCE = 0x2
_SER_NONE = 0x0
_SER_JSON = 0x1
_COMP_GZIP = 0x1
_SUCCESS_CODES = {0, 1000, 20000000}


@dataclass
class VoiceAiResult:
    ts: str
    audio_path: str
    duration_seconds: float
    sample_rate: int
    transcript: str
    intent: str
    reply_text: str
    action: str


def now_text() -> str:
    return datetime.now(CST).isoformat(timespec="seconds")


def wav_info(path: Path) -> tuple[float, int]:
    with wave.open(str(path), "rb") as wav_file:
        frames = wav_file.getnframes()
        sample_rate = wav_file.getframerate()
        duration = frames / sample_rate if sample_rate else 0.0
    return duration, sample_rate


def read_wav_pcm_16k_mono(path: Path) -> bytes:
    with wave.open(str(path), "rb") as wav_file:
        sample_rate = wav_file.getframerate()
        sample_width = wav_file.getsampwidth()
        channels = wav_file.getnchannels()
        if sample_rate != 16000 or sample_width != 2 or channels != 1:
            raise ValueError(
                f"豆包 ASR 当前入口要求 16kHz/16-bit/mono WAV，实际是 {sample_rate}Hz/{sample_width * 8}bit/{channels}ch"
            )
        return wav_file.readframes(wav_file.getnframes())


def _doubao_header(*, msg_type: int, flags: int, serialization: int, compression: int) -> bytes:
    return bytes([
        0x11,
        (msg_type << 4) | flags,
        (serialization << 4) | compression,
        0x00,
    ])


def _doubao_full_request(payload: dict) -> bytes:
    body = gzip.compress(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    return (
        _doubao_header(
            msg_type=_MSG_FULL_CLIENT_REQ,
            flags=_FLAG_NO_SEQUENCE,
            serialization=_SER_JSON,
            compression=_COMP_GZIP,
        )
        + struct.pack(">I", len(body))
        + body
    )


def _doubao_audio_request(audio: bytes, *, final: bool = False) -> bytes:
    body = gzip.compress(audio)
    return (
        _doubao_header(
            msg_type=_MSG_AUDIO_ONLY_REQ,
            flags=_FLAG_FINAL_NO_SEQUENCE if final else _FLAG_NO_SEQUENCE,
            serialization=_SER_NONE,
            compression=_COMP_GZIP,
        )
        + struct.pack(">I", len(body))
        + body
    )


def _doubao_parse_frame(data: bytes) -> tuple[int, int, dict]:
    if len(data) < 8:
        raise ValueError("豆包 ASR 返回帧过短")
    header_size = (data[0] & 0x0F) * 4
    msg_type = (data[1] >> 4) & 0x0F
    flags = data[1] & 0x0F
    compression = data[2] & 0x0F
    offset = header_size

    if msg_type == _MSG_ERROR:
        error_code = struct.unpack(">I", data[offset:offset + 4])[0]
        offset += 4
        payload_size = struct.unpack(">I", data[offset:offset + 4])[0]
        offset += 4
        payload = data[offset:offset + payload_size]
        if compression == _COMP_GZIP:
            payload = gzip.decompress(payload)
        message = payload.decode("utf-8", errors="replace")
        raise RuntimeError(f"豆包 ASR 服务错误 code={error_code}: {message}")

    if len(data) < offset + 4:
        raise ValueError("豆包 ASR 返回帧缺少 payload size")
    payload_size = struct.unpack(">I", data[offset:offset + 4])[0]
    offset += 4
    payload = data[offset:offset + payload_size]
    if compression == _COMP_GZIP:
        payload = gzip.decompress(payload)
    body = json.loads(payload.decode("utf-8")) if payload else {}
    return msg_type, flags, body


def _doubao_extract_text(payload: dict) -> str:
    texts: list[str] = []
    result = payload.get("result") or {}
    if isinstance(result, dict):
        utterances = result.get("utterances") or []
        if isinstance(utterances, list):
            for utterance in utterances:
                if isinstance(utterance, dict) and utterance.get("text"):
                    texts.append(str(utterance["text"]))
        if not texts and result.get("text"):
            texts.append(str(result["text"]))
    if not texts and payload.get("text"):
        texts.append(str(payload["text"]))
    return "".join(texts).strip()


def _ark_extract_output_text(payload: dict) -> str:
    if isinstance(payload.get("output_text"), str):
        return payload["output_text"].strip()

    texts: list[str] = []
    output = payload.get("output") or []
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content") or []
            if isinstance(content, list):
                for part in content:
                    if not isinstance(part, dict):
                        continue
                    text = part.get("text") or part.get("output_text")
                    if isinstance(text, str):
                        texts.append(text)
            text = item.get("text")
            if isinstance(text, str):
                texts.append(text)

    choices = payload.get("choices") or []
    if isinstance(choices, list):
        for choice in choices:
            if not isinstance(choice, dict):
                continue
            message = choice.get("message") or {}
            if isinstance(message, dict):
                content = message.get("content")
                if isinstance(content, str):
                    texts.append(content)
                elif isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict) and isinstance(part.get("text"), str):
                            texts.append(part["text"])

    return "".join(texts).strip()


def _clean_transcript_text(text: str) -> str:
    text = text.strip()
    if not text:
        return ""

    # Prefer JSON if the model follows the prompt and returns {"transcript": "..."}.
    try:
        data = json.loads(text)
        if isinstance(data, dict) and isinstance(data.get("transcript"), str):
            return data["transcript"].strip()
    except json.JSONDecodeError:
        pass

    match = re.search(r'"transcript"\s*:\s*"([^"]*)"', text)
    if match:
        return match.group(1).strip()

    prefixes = ("转写：", "转写:", "识别结果：", "识别结果:", "文本：", "文本:")
    for prefix in prefixes:
        if text.startswith(prefix):
            return text[len(prefix):].strip()
    return text


def _ark_audio_content(path: Path, prompt: str) -> list[dict]:
    audio_b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    audio_data_url = f"data:audio/wav;base64,{audio_b64}"

    if ARK_AUDIO_FORMAT == "audio_url":
        return [
            {
                "type": "audio_url",
                "audio_url": {
                    "url": audio_data_url,
                },
            },
            {
                "type": "input_text",
                "text": prompt,
            },
        ]

    if ARK_AUDIO_FORMAT == "input_audio_url":
        return [
            {
                "type": "input_audio",
                "audio_url": audio_data_url,
            },
            {
                "type": "input_text",
                "text": prompt,
            },
        ]

    if ARK_AUDIO_FORMAT == "input_audio_data":
        return [
            {
                "type": "input_audio",
                "data": audio_b64,
                "format": "wav",
            },
            {
                "type": "input_text",
                "text": prompt,
            },
        ]

    if ARK_AUDIO_FORMAT == "file_data":
        return [
            {
                "type": "input_file",
                "filename": path.name,
                "file_data": audio_data_url,
            },
            {
                "type": "input_text",
                "text": prompt,
            },
        ]

    raise ValueError(
        "ARK_AUDIO_FORMAT 只能是 audio_url / input_audio_url / input_audio_data / file_data"
    )


def recognize_audio_ark(path: Path, *, timeout: float = 30.0) -> str:
    try:
        import requests
    except ImportError as exc:
        raise RuntimeError("缺少 requests。请运行：python -m pip install requests") from exc

    api_key = os.getenv("ARK_API_KEY")
    model = os.getenv("ARK_MODEL", ARK_DEFAULT_MODEL)
    if not api_key:
        raise RuntimeError("缺少 ARK_API_KEY。请先运行：$env:ARK_API_KEY=\"你的 ark-... API Key\"")

    prompt = (
        "请识别这段老人语音。只输出 JSON，不要解释。"
        "格式必须是：{\"transcript\":\"识别到的中文\"}。"
        "如果听不清，transcript 置为空字符串。"
    )
    body = {
        "model": model,
        "input": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "请处理下面的老人语音。",
                    },
                    *_ark_audio_content(path, prompt),
                ],
            }
        ],
    }

    print(f"ark_audio_request -> model={model} format={ARK_AUDIO_FORMAT} audio={path.name} bytes={path.stat().st_size}", flush=True)
    response = requests.post(
        ARK_RESPONSES_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=body,
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise RuntimeError(f"Ark audio request failed HTTP {response.status_code}: {response.text[:1000]}")

    payload = response.json()
    output_text = _ark_extract_output_text(payload)
    transcript = _clean_transcript_text(output_text)
    print(f"ark_audio_transcript -> {transcript or '<empty>'}", flush=True)
    return transcript


def recognize_audio_doubao(path: Path, *, timeout: float = 20.0) -> str:
    try:
        import websocket
    except ImportError as exc:
        raise RuntimeError(
            "缺少 websocket-client。请先运行：python -m pip install websocket-client"
        ) from exc

    api_key = os.getenv("DOUBAO_ASR_API_KEY") or os.getenv("VOLCENGINE_ASR_API_KEY")
    app_key = os.getenv("DOUBAO_ASR_APP_KEY") or os.getenv("VOLCENGINE_ASR_APP_KEY")
    access_key = os.getenv("DOUBAO_ASR_ACCESS_KEY") or os.getenv("VOLCENGINE_ASR_ACCESS_KEY")
    if not api_key and not (app_key and access_key):
        raise RuntimeError(
            "缺少豆包 ASR 凭据。请设置 DOUBAO_ASR_API_KEY，或设置 DOUBAO_ASR_APP_KEY + DOUBAO_ASR_ACCESS_KEY。"
        )
    if api_key and api_key.startswith("ark-"):
        raise RuntimeError(
            "你当前设置的是 ark- 开头的大模型 API Key，它不能用于 openspeech 豆包 ASR。"
            "请在火山引擎语音识别/大模型流式语音识别页面获取 ASR 专用 API Key，"
            "或使用旧版 DOUBAO_ASR_APP_KEY + DOUBAO_ASR_ACCESS_KEY。"
        )

    pcm = read_wav_pcm_16k_mono(path)
    request_id = str(uuid.uuid4())
    headers = [
        f"X-Api-Resource-Id: {os.getenv('DOUBAO_ASR_RESOURCE_ID', DOUBAO_ASR_RESOURCE_ID)}",
        f"X-Api-Request-Id: {request_id}",
        "X-Api-Sequence: -1",
        f"X-Api-Connect-Id: {uuid.uuid4()}",
    ]
    if api_key:
        headers.append(f"X-Api-Key: {api_key}")
    else:
        headers.append(f"X-Api-App-Key: {app_key}")
        headers.append(f"X-Api-Access-Key: {access_key}")

    payload = {
        "user": {"uid": "esp32c5-csi-demo"},
        "audio": {
            "format": "pcm",
            "codec": "raw",
            "rate": 16000,
            "bits": 16,
            "channel": 1,
        },
        "request": {
            "model_name": "bigmodel",
            "enable_nonstream": True,
            "enable_itn": True,
            "enable_punc": True,
            "show_utterances": True,
            "result_type": "single",
        },
    }

    print(f"doubao_asr_connecting -> audio={path.name} bytes={len(pcm)} timeout={timeout}s", flush=True)
    ws = websocket.create_connection(DOUBAO_ASR_URL, header=headers, timeout=timeout)
    final_text = ""
    try:
        print(f"doubao_asr_connected -> request_id={request_id}", flush=True)
        ws.send_binary(_doubao_full_request(payload))

        # 200ms per chunk at 16kHz/16-bit/mono: 16000 * 2 / 5 = 6400 bytes.
        chunk_bytes = 6400
        for offset in range(0, len(pcm), chunk_bytes):
            ws.send_binary(_doubao_audio_request(pcm[offset:offset + chunk_bytes]))
        ws.send_binary(_doubao_audio_request(b"", final=True))

        while True:
            msg = ws.recv()
            if not isinstance(msg, (bytes, bytearray)):
                continue
            msg_type, flags, body = _doubao_parse_frame(bytes(msg))
            if msg_type != _MSG_FULL_SERVER_RESP:
                continue

            code = int(body.get("code", body.get("status_code", 0)) or 0)
            if code not in _SUCCESS_CODES:
                raise RuntimeError(f"豆包 ASR 识别失败 code={code}: {body}")

            text = _doubao_extract_text(body)
            if text:
                final_text = text
                print(f"doubao_asr_partial -> {final_text}", flush=True)
            if flags == _FLAG_FINAL_NO_SEQUENCE:
                break
    finally:
        ws.close()

    return final_text.strip()


def recognize_audio_placeholder(
    path: Path,
    mock_text: str = "",
    mock_input: bool = False,
    asr_provider: str = "placeholder",
    asr_timeout: float = 20.0,
) -> str:
    """Stage-4 entry point.

    The rest of the pipeline can stay the same once this function returns
    recognized Chinese text.
    """
    if mock_input:
        print(f"请输入这段录音的模拟识别文字 [{path.name}]，例如：我没事 / 呼叫家属 / 救命")
        return input("> ").strip()
    if asr_provider == "ark-audio":
        return recognize_audio_ark(path, timeout=asr_timeout)
    if asr_provider == "doubao":
        return recognize_audio_doubao(path, timeout=asr_timeout)
    return mock_text.strip()


def classify_intent(transcript: str) -> tuple[str, str, str]:
    text = transcript.replace("，", "").replace("。", "").replace("！", "").replace(" ", "")

    if not text:
        return (
            "unknown",
            "没有识别到有效语音内容，请家属及时确认。",
            "keep_alert",
        )

    if any(keyword in text for keyword in ("我没事", "没事", "不用", "不要报警", "取消报警", "安全")):
        return (
            "elder_ack_ok",
            "已收到确认，暂不升级报警，请继续保持关注。",
            "acknowledge",
        )

    if any(keyword in text for keyword in ("呼叫家属", "联系家属", "打电话", "叫人", "帮我", "请求帮助", "需要帮助", "帮忙", "求助", "帮帮我")):
        return (
            "request_family_help",
            "已收到求助意图，建议立即通知家属。",
            "notify_family",
        )

    if any(keyword in text for keyword in ("报警", "救命", "摔倒", "不舒服", "疼")):
        return (
            "emergency_help",
            "检测到紧急求助意图，请立即处理。",
            "emergency_notify",
        )

    return (
        "general_reply",
        "已收到语音回复，后续可接入大模型生成更自然的回答。",
        "log_only",
    )


def process_audio(path: Path, mock_text: str, mock_input: bool, asr_provider: str, asr_timeout: float) -> VoiceAiResult:
    duration, sample_rate = wav_info(path)
    transcript = recognize_audio_placeholder(
        path,
        mock_text=mock_text,
        mock_input=mock_input,
        asr_provider=asr_provider,
        asr_timeout=asr_timeout,
    )
    intent, reply_text, action = classify_intent(transcript)
    return VoiceAiResult(
        ts=now_text(),
        audio_path=str(path),
        duration_seconds=round(duration, 3),
        sample_rate=sample_rate,
        transcript=transcript,
        intent=intent,
        reply_text=reply_text,
        action=action,
    )


def append_jsonl(path: Path, item: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def write_latest(path: Path, item: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def wav_files(capture_dir: Path) -> Iterable[Path]:
    return sorted(capture_dir.glob("*.wav"), key=lambda p: p.stat().st_mtime)


def load_mqtt():
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        return None
    return mqtt


def make_mqtt_client(mqtt, client_id: str):
    try:
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    except Exception:
        return mqtt.Client(client_id=client_id)


def publish_voice_result_mqtt(args: argparse.Namespace, result: VoiceAiResult) -> bool:
    if not args.mqtt_host:
        return False

    mqtt = load_mqtt()
    if mqtt is None:
        print("voice_mqtt_warning -> 缺少 paho-mqtt，安装：python -m pip install paho-mqtt")
        return False

    topic = f"{args.topic_prefix}/{args.device_id}/voice"
    payload = {
        "schema_version": "1.0",
        "device_id": args.device_id,
        "timestamp_ms": int(time.time() * 1000),
        "ts": result.ts,
        "audio_path": result.audio_path,
        "duration_seconds": result.duration_seconds,
        "sample_rate": result.sample_rate,
        "transcript": result.transcript,
        "intent": result.intent,
        "action": result.action,
        "reply_text": result.reply_text,
        "requires_notification": result.action in {"notify_family", "emergency_notify", "keep_alert"},
    }

    client = make_mqtt_client(mqtt, f"{args.device_id}-voice-ai")
    if args.mqtt_username:
        client.username_pw_set(args.mqtt_username, args.mqtt_password)

    try:
        client.connect(args.mqtt_host, args.mqtt_port, keepalive=30)
        client.loop_start()
        info = client.publish(topic, json.dumps(payload, ensure_ascii=False), qos=1, retain=True)
        info.wait_for_publish(timeout=3)
        print(f"voice_mqtt_published -> topic={topic} action={result.action}")
        return True
    except Exception as exc:
        print(f"voice_mqtt_error -> {exc}")
        return False
    finally:
        try:
            client.loop_stop()
            client.disconnect()
        except Exception:
            pass


def prune_old_wavs(capture_dir: Path, keep_latest: int) -> int:
    if keep_latest <= 0:
        return 0

    files = list(wav_files(capture_dir))
    old_files = files[:-keep_latest]
    deleted = 0
    for path in old_files:
        try:
            path.unlink()
            deleted += 1
        except OSError as exc:
            print(f"voice_ai_cleanup_warning -> cannot delete {path}: {exc}")
    return deleted


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage-4 voice AI gateway: watch C5 microphone WAV files and produce structured intent results.")
    parser.add_argument("--capture-dir", type=Path, default=DEFAULT_CAPTURE_DIR, help="Directory where csi_bridge saves C5 microphone WAV files.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for structured voice AI results.")
    parser.add_argument("--asr-provider", choices=("placeholder", "doubao", "ark-audio"), default="placeholder", help="ASR provider. Use ark-audio with ARK_API_KEY/ARK_MODEL, or doubao with openspeech ASR keys.")
    parser.add_argument("--mock-text", default="", help="Temporary recognized text for entrance testing before real ASR is connected, e.g. 我没事.")
    parser.add_argument("--mock-input", action="store_true", help="Prompt for a mock transcript every time a new WAV is detected. Useful for testing 我没事 / 呼叫家属 before ASR is connected.")
    parser.add_argument("--once", action="store_true", help="Process current WAV files once and exit.")
    parser.add_argument("--only-new", action=argparse.BooleanOptionalAction, default=False, help="When watching, ignore WAV files that already exist at startup. Default: false, so existing WAV files are processed too.")
    parser.add_argument("--keep-wav", type=int, default=20, help="Keep only the latest N WAV files in the capture directory after processing. Default: 20.")
    parser.add_argument("--poll-interval", type=float, default=0.5)
    parser.add_argument("--asr-timeout", type=float, default=12.0, help="Seconds to wait for Doubao ASR websocket connect/read before reporting an error.")
    parser.add_argument("--mqtt-host", default="", help="Optional MQTT broker host. If set, publish voice AI results to 小丙 MQTT.")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--mqtt-username", default="yindun")
    parser.add_argument("--mqtt-password", default="")
    parser.add_argument("--device-id", default="esp32c5-csi-demo")
    parser.add_argument("--topic-prefix", default="yindun/v1")
    args = parser.parse_args()

    args.capture_dir.mkdir(parents=True, exist_ok=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = args.output_dir / "voice_ai_events.jsonl"
    latest_path = args.output_dir / "latest_voice_ai.json"

    seen: set[Path] = set()
    if args.only_new and not args.once:
        seen.update(wav_files(args.capture_dir))
        print(f"Startup existing WAV files ignored: {len(seen)}")

    print(f"Watching C5 voice captures: {args.capture_dir}")
    print(f"Writing voice AI results: {args.output_dir}")
    print(f"ASR provider: {args.asr_provider}")
    if args.mock_text:
        print(f"Mock transcript: {args.mock_text}")
    elif args.mock_input:
        print("Mock transcript: interactive input for every WAV")
    elif args.asr_provider == "doubao":
        print("Doubao ASR enabled. Credentials are read from environment variables.")
    elif args.asr_provider == "ark-audio":
        print(f"Ark audio understanding enabled. Model: {os.getenv('ARK_MODEL', ARK_DEFAULT_MODEL)}")
    else:
        print("No mock transcript set. Results will be intent=unknown until real ASR is connected.")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            pending = [path for path in wav_files(args.capture_dir) if path not in seen]
            for path in pending:
                # Wait briefly so bridge has fully closed the WAV file.
                time.sleep(0.1)
                seen.add(path)
                print(f"voice_ai_processing -> {path.name}")
                try:
                    result = process_audio(
                        path,
                        mock_text=args.mock_text,
                        mock_input=args.mock_input,
                        asr_provider=args.asr_provider,
                        asr_timeout=args.asr_timeout,
                    )
                except Exception as exc:
                    print(f"voice_ai_error -> {path}: {exc}")
                    continue

                body = asdict(result)
                append_jsonl(jsonl_path, body)
                write_latest(latest_path, body)
                publish_voice_result_mqtt(args, result)
                deleted = prune_old_wavs(args.capture_dir, args.keep_wav)
                print(
                    "voice_ai -> "
                    f"audio={path.name} "
                    f"duration={result.duration_seconds}s "
                    f"text={result.transcript or '<empty>'} "
                    f"intent={result.intent} "
                    f"action={result.action} "
                    f"reply={result.reply_text} "
                    f"cleanup_deleted={deleted}"
                )

            if args.once:
                return 0
            time.sleep(args.poll_interval)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
