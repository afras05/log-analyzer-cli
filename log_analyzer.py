#!/usr/bin/env python3
"""Streaming HTTP log analyzer with latency percentiles and anomaly detection."""

import argparse
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Iterable

LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\S+)\s+"
    r"(?P<ip>\S+)\s+"
    r"(?P<method>\S+)\s+"
    r"(?P<endpoint>\S+)\s+"
    r"(?P<status>\d{3})\s+"
    r"(?P<latency>\d+(?:\.\d+)?)ms$"
)


@dataclass
class AnalysisResult:
    total_lines: int = 0
    malformed_lines: int = 0
    status_counts: Counter = field(default_factory=Counter)
    endpoint_counts: Counter = field(default_factory=Counter)
    latencies_ms: list[float] = field(default_factory=list)
    bucket_totals: Counter = field(default_factory=Counter)
    bucket_5xx: Counter = field(default_factory=Counter)
    elapsed_sec: float = 0.0


def percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = (pct / 100.0) * (len(sorted_values) - 1)
    lo = int(idx)
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = idx - lo
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * frac


def analyze_stream(lines: Iterable[str]) -> AnalysisResult:
    start = time.perf_counter()
    res = AnalysisResult()

    for line in lines:
        line = line.strip()
        if not line:
            continue
        match = LOG_PATTERN.match(line)
        if not match:
            res.malformed_lines += 1
            continue

        res.total_lines += 1
        status = int(match.group("status"))
        endpoint = match.group("endpoint")
        latency = float(match.group("latency"))
        # Bucket by minute (YYYY-MM-DDTHH:MM)
        minute_bucket = match.group("timestamp")[:16]

        res.status_counts[status] += 1
        res.endpoint_counts[endpoint] += 1
        res.latencies_ms.append(latency)
        res.bucket_totals[minute_bucket] += 1
        if status >= 500:
            res.bucket_5xx[minute_bucket] += 1

    res.elapsed_sec = time.perf_counter() - start
    return res


def detect_anomalies(res: AnalysisResult, error_threshold: float, latency_threshold: float) -> list[str]:
    alerts: list[str] = []

    for bucket in sorted(res.bucket_totals):
        total = res.bucket_totals[bucket]
        errors = res.bucket_5xx[bucket]
        rate = (errors / total) * 100.0
        if rate >= error_threshold:
            alerts.append(
                f"[HIGH 5xx RATE] {bucket}Z -> {errors}/{total} ({rate:.1f}% 5xx errors)"
            )

    high_latency_count = sum(1 for v in res.latencies_ms if v >= latency_threshold)
    if high_latency_count > 0:
        pct = (high_latency_count / res.total_lines) * 100.0
        alerts.append(
            f"[LATENCY SPIKE] {high_latency_count:,} requests ({pct:.2f}%) >= {latency_threshold:.0f}ms"
        )

    return alerts


def format_report(res: AnalysisResult, error_threshold: float, latency_threshold: float) -> str:
    sorted_lat = sorted(res.latencies_ms)
    throughput = res.total_lines / res.elapsed_sec if res.elapsed_sec > 0 else 0.0

    lines = [
        "=== Log Analysis Report ===",
        f"Processed lines : {res.total_lines:,} (malformed: {res.malformed_lines:,})",
        f"Elapsed time    : {res.elapsed_sec:.3f}s ({throughput:,.0f} lines/sec)",
        "",
        "--- Latency Percentiles ---",
        f"p50 : {percentile(sorted_lat, 50):.2f} ms",
        f"p95 : {percentile(sorted_lat, 95):.2f} ms",
        f"p99 : {percentile(sorted_lat, 99):.2f} ms",
        f"max : {sorted_lat[-1] if sorted_lat else 0.0:.2f} ms",
        "",
        "--- HTTP Status Codes ---",
    ]
    for code, count in sorted(res.status_counts.items()):
        pct = (count / res.total_lines) * 100.0 if res.total_lines else 0.0
        lines.append(f"{code}: {count:,} ({pct:.2f}%)")

    lines.append("")
    lines.append("--- Top Endpoints ---")
    for ep, count in res.endpoint_counts.most_common(5):
        lines.append(f"{ep:<22} {count:,}")

    alerts = detect_anomalies(res, error_threshold, latency_threshold)
    lines.append("")
    lines.append("--- Anomalies Detected ---")
    if alerts:
        lines.extend(alerts)
    else:
        lines.append("None")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze HTTP access logs and detect anomalies.")
    parser.add_argument("logfile", help="Path to the access log file")
    parser.add_argument(
        "--error-threshold",
        type=float,
        default=10.0,
        help="5xx error rate threshold (%) per minute bucket (default: 10.0)",
    )
    parser.add_argument(
        "--latency-threshold",
        type=float,
        default=500.0,
        help="High latency alert threshold in ms (default: 500.0)",
    )
    args = parser.parse_args()

    with open(args.logfile, "r", encoding="utf-8") as f:
        result = analyze_stream(f)

    print(format_report(result, args.error_threshold, args.latency_threshold))


if __name__ == "__main__":
    main()