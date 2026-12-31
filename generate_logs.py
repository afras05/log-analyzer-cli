#!/usr/bin/env python3
"""Generate synthetic HTTP access logs with injected error and latency spikes."""

import argparse
import random
from datetime import datetime, timedelta, timezone

ENDPOINTS = [
    "/api/v1/orders",
    "/api/v1/users",
    "/api/v1/inventory",
    "/api/v1/auth/login",
    "/api/v1/health",
]
METHODS = ["GET", "GET", "GET", "POST", "PUT"]


def generate_logs(output_path: str, num_lines: int, seed: int = 42) -> None:
    rng = random.Random(seed)
    start_time = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

    with open(output_path, "w", encoding="utf-8") as f:
        for i in range(num_lines):
            ts = start_time + timedelta(milliseconds=i * rng.randint(5, 25))
            endpoint = rng.choice(ENDPOINTS)
            method = rng.choice(METHODS)

            # Inject a realistic incident window (between 40% and 45% of the log)
            in_incident = (0.40 * num_lines) <= i <= (0.45 * num_lines)
            if in_incident:
                status = rng.choices([200, 500, 502, 503], weights=[45, 25, 15, 15])[0]
                latency_ms = round(rng.uniform(450, 2200), 2)
            else:
                status = rng.choices([200, 201, 400, 404, 500], weights=[82, 8, 5, 4, 1])[0]
                latency_ms = round(max(5.0, rng.gauss(65, 25)), 2)

            ip = f"10.0.{rng.randint(1, 20)}.{rng.randint(1, 254)}"
            f.write(
                f"{ts.isoformat()} {ip} {method} {endpoint} {status} {latency_ms}ms\n"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate mock HTTP access logs.")
    parser.add_argument("-o", "--output", default="sample.log", help="Output file path")
    parser.add_argument("-n", "--lines", type=int, default=100_000, help="Number of log lines")
    args = parser.parse_args()

    generate_logs(args.output, args.lines)
    print(f"Generated {args.lines:,} log lines in {args.output}")


if __name__ == "__main__":
    main()