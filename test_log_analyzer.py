from log_analyzer import analyze_stream, detect_anomalies, percentile


def test_percentile_calculation():
    data = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert percentile(data, 50) == 30.0
    assert percentile(data, 0) == 10.0
    assert percentile(data, 100) == 50.0


def test_analyze_stream_and_malformed_lines():
    sample = [
        "2026-12-30T12:00:01+00:00 10.0.0.1 GET /api/v1/orders 200 45.5ms",
        "bad log line here",
        "2026-12-30T12:00:02+00:00 10.0.0.2 POST /api/v1/orders 500 820.0ms",
    ]
    res = analyze_stream(sample)
    assert res.total_lines == 2
    assert res.malformed_lines == 1
    assert res.status_counts[200] == 1
    assert res.status_counts[500] == 1


def test_detect_anomalies_flags_5xx_and_latency():
    sample = [
        "2026-12-30T12:01:00+00:00 10.0.0.1 GET /api/v1/users 503 900.0ms",
        "2026-12-30T12:01:01+00:00 10.0.0.1 GET /api/v1/users 200 50.0ms",
    ]
    res = analyze_stream(sample)
    alerts = detect_anomalies(res, error_threshold=20.0, latency_threshold=500.0)
    assert any("HIGH 5xx RATE" in a for a in alerts)
    assert any("LATENCY SPIKE" in a for a in alerts)