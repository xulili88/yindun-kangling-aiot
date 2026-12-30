from __future__ import annotations

import argparse
import re
import statistics
from pathlib import Path


ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
NUMBER_RE = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)")


def parse_number(value: str) -> float:
    value = ANSI_RE.sub("", value)
    match = NUMBER_RE.search(value)
    if not match:
        raise ValueError(value)
    return float(match.group(0))


def read_log_text(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-16", "utf-16-le"):
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        if "RADAR_DADA" in text or "CSI_DATA" in text:
            return text
    return data.decode("utf-8", errors="ignore")


def parse_log(path: Path) -> list[dict[str, float | int]]:
    rows: list[dict[str, float | int]] = []
    for line in read_log_text(path).splitlines():
        if "RADAR_DADA" not in line:
            continue
        parts = [part.strip() for part in line[line.find("RADAR_DADA") :].split(",")]
        if len(parts) < 11:
            continue
        try:
            rows.append(
                {
                    "wander": parse_number(parts[3]),
                    "someone_threshold": parse_number(parts[5]),
                    "someone_status": int(parse_number(parts[6])),
                    "jitter": parse_number(parts[7]),
                    "move_threshold": parse_number(parts[9]),
                    "move_status": int(parse_number(parts[10])),
                }
            )
        except ValueError:
            continue
    return rows


def describe(values: list[float]) -> str:
    if not values:
        return "no data"
    return (
        f"min={min(values):.6f}, "
        f"median={statistics.median(values):.6f}, "
        f"mean={statistics.fmean(values):.6f}, "
        f"max={max(values):.6f}"
    )


def true_rate(values: list[int]) -> str:
    if not values:
        return "no data"
    return f"{sum(values) / len(values):.2%}"


def summarize(path: Path) -> str:
    rows = parse_log(path)
    lines = [
        f"=== {path.name}: {len(rows)} rows ===",
        "wander: " + describe([float(row["wander"]) for row in rows]),
        "jitter: " + describe([float(row["jitter"]) for row in rows]),
        "presence true rate: "
        + true_rate([int(row["someone_status"]) for row in rows]),
        "motion true rate: " + true_rate([int(row["move_status"]) for row in rows]),
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Summarize ESP-Radar RADAR_DADA CSI logs for CSI-only thresholds."
    )
    parser.add_argument("files", nargs="+", help="csi_empty/csi_active/csi_still log files")
    args = parser.parse_args()

    for name in args.files:
        print(summarize(Path(name)))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
