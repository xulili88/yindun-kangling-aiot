#!/usr/bin/env python3
"""Convert simple PCM WAV files to C arrays for ESP-IDF firmware.

Input files are expected to be uncompressed PCM WAV. The script converts them to
16 kHz, 16-bit, mono by down-sampling integer-rate sources such as 48 kHz and
averaging stereo channels.
"""

from __future__ import annotations

import argparse
import audioop
import pathlib
import textwrap
import wave


TARGET_RATE = 16_000
TARGET_PEAK = 12_000


ASSETS = (
    ("long_still", "long_still.wav"),
    ("sedentary_candidate", "sedentary_candidate.wav"),
    ("fall_candidate", "fall_candidate.wav"),
)


def read_wav_mono_16k(path: pathlib.Path) -> list[int]:
    with wave.open(str(path), "rb") as wav:
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
        comp = wav.getcomptype()

    if comp != "NONE":
        raise ValueError(f"{path.name}: unsupported WAV compression {comp}")

    if sample_width != 2:
        frames = audioop.lin2lin(frames, sample_width, 2)
        sample_width = 2

    if channels > 1:
        weights = [1.0 / channels] * channels
        frames = audioop.tomono(frames, sample_width, weights[0], weights[1] if channels > 1 else 0)
        channels = 1

    if rate != TARGET_RATE:
        if rate % TARGET_RATE == 0:
            step = rate // TARGET_RATE
            samples = [
                int.from_bytes(frames[i : i + 2], "little", signed=True)
                for i in range(0, len(frames), 2)
            ]
            samples = samples[::step]
        else:
            frames, _ = audioop.ratecv(frames, sample_width, channels, rate, TARGET_RATE, None)
            samples = [
                int.from_bytes(frames[i : i + 2], "little", signed=True)
                for i in range(0, len(frames), 2)
            ]
    else:
        samples = [
            int.from_bytes(frames[i : i + 2], "little", signed=True)
            for i in range(0, len(frames), 2)
        ]

    peak = max((abs(v) for v in samples), default=0)
    if peak > 0:
        scale = min(1.0, TARGET_PEAK / peak)
        samples = [max(-32768, min(32767, int(v * scale))) for v in samples]

    return samples


def format_array(name: str, samples: list[int]) -> str:
    lines = []
    for i in range(0, len(samples), 12):
        lines.append("    " + ", ".join(str(v) for v in samples[i : i + 12]) + ",")
    return "\n".join(
        [
            f"const int16_t g_voice_{name}[] = {{",
            *lines,
            "};",
            f"const uint32_t g_voice_{name}_len = {len(samples)};",
            "",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True, type=pathlib.Path)
    parser.add_argument("--out-dir", required=True, type=pathlib.Path)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    converted: list[tuple[str, list[int]]] = []

    for symbol, filename in ASSETS:
        path = args.input_dir / filename
        samples = read_wav_mono_16k(path)
        converted.append((symbol, samples))
        print(f"{filename}: {len(samples)} samples, {len(samples) / TARGET_RATE:.2f}s")

    header = """\
    #pragma once

    #include <stdint.h>

    #define PROJECT_VOICE_ASSET_SAMPLE_RATE_HZ 16000

    extern const int16_t g_voice_long_still[];
    extern const uint32_t g_voice_long_still_len;
    extern const int16_t g_voice_sedentary_candidate[];
    extern const uint32_t g_voice_sedentary_candidate_len;
    extern const int16_t g_voice_fall_candidate[];
    extern const uint32_t g_voice_fall_candidate_len;
    """

    source_parts = [
        '#include "project_voice_assets.h"',
        "",
    ]
    for symbol, samples in converted:
        source_parts.append(format_array(symbol, samples))

    (args.out_dir / "project_voice_assets.h").write_text(textwrap.dedent(header), encoding="utf-8")
    (args.out_dir / "project_voice_assets.c").write_text("\n".join(source_parts), encoding="utf-8")


if __name__ == "__main__":
    main()
