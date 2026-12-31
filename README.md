# Log Analyzer & Anomaly Detector CLI

A lightweight, streaming command-line tool in Python that parses HTTP access logs, computes latency percentiles (`p50`, `p95`, `p99`), and flags anomalous `5xx` error-rate windows and latency spikes.

## Features
- **Streaming Parser:** Processes large log files line-by-line with compiled regex matching.
- **Latency Metrics:** Computes `p50`, `p95`, `p99`, and `max` latency with linear interpolation.
- **Anomaly Detection:** Flags per-minute `5xx` error bursts and configurable high-latency outliers.
- **Synthetic Log Generator:** Includes `generate_logs.py` to generate test logs with injected incidents.

## Quick Start
```bash
# 1. Generate 100,000 synthetic log lines
python generate_logs.py -n 100000 -o sample.log

# 2. Run the analyzer
python log_analyzer.py sample.log --error-threshold 10 --latency-threshold 500

# 3. Run unit tests
python -m pytest -v
```

## Example Output

```text
=== Log Analysis Report ===
Processed lines : 100,000 (malformed: 0)
Elapsed time    : 0.395s (253,019 lines/sec)

--- Latency Percentiles ---
p50 : 66.72 ms
p95 : 450.54 ms
p99 : 1849.52 ms
max : 2199.74 ms

--- HTTP Status Codes ---
200: 80,293 (80.29%)
201: 7,549 (7.55%)
400: 4,704 (4.70%)
404: 3,746 (3.75%)
500: 2,205 (2.21%)
502: 755 (0.76%)
503: 748 (0.75%)

--- Top Endpoints ---
/api/v1/inventory      20,080
/api/v1/users          20,046
/api/v1/auth/login     19,990
/api/v1/health         19,962
/api/v1/orders         19,922

--- Anomalies Detected ---
[LATENCY SPIKE] 4,863 requests (4.86%) >= 500ms
```

## Project Structure

```text
log-analyzer-cli/
├── generate_logs.py      # Generates synthetic HTTP access logs with injected spikes
├── log_analyzer.py       # Streaming CLI parser & anomaly detector
├── test_log_analyzer.py  # Unit tests (pytest)
├── .gitignore
└── README.md
```