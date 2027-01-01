"""Turn bench JSON files into one table: cost per listening hour and latency.

    python scripts/cloud_bench/summarize.py scripts/cloud_bench/results/*.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# 1 USD in VND for the margin column (Vietcombank sell rate, mid-December 2026
# is around this; change it when it moves).
VND_PER_USD = 26_400


def _rows(reports: list[dict]) -> list[str]:
    lines = []
    for r in reports:
        if "error" in r:
            lines.append(f"| {r.get('label') or r.get('args', '?')} | lỗi: {r['error']} | | | | | |")
            continue
        s = r.get("single_stream", {})
        cost = r.get("cost", {})
        full = cost.get("usd_per_audio_hour_full_load")
        half = cost.get("usd_per_audio_hour_50pct")
        lines.append(
            "| {label} | {engine} | {load} s | {rtf} | {ttfa} s | {x}x | {full} | {half} |".format(
                label=r.get("label", "").replace("_", " "),
                engine=r.get("engine"),
                load=r.get("load_s"),
                rtf=s.get("rtf_overall"),
                ttfa=s.get("ttfa_median_s"),
                x=r.get("best_throughput_x"),
                full=f"${full:.3f}" if full is not None else "-",
                half=f"${half:.3f}" if half is not None else "-",
            )
        )
    return lines


def table(reports: list[dict]) -> str:
    head = [
        "| Máy | Giọng | Nạp | RTF 1 luồng | Câu đầu (trung vị) | Thông lượng tốt nhất | USD/giờ nghe (chạy kín) | USD/giờ nghe (bận 50%) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    return "\n".join(head + _rows(reports)) + "\n"


def main(paths: list[str]) -> None:
    reports: list[dict] = []
    for path in paths:
        data = json.loads(Path(path).read_text())
        reports.extend(data if isinstance(data, list) else [data])
    print(table(reports))


if __name__ == "__main__":
    main(sys.argv[1:])
