from __future__ import annotations

import pytest

from telemetry_validator import AnomalyDetector, MultiGateTelemetryValidator


def test_anomaly_detector_statistical_bounds() -> None:
    """Asserts standard deviation boundary evaluation across baseline and spike values."""
    detector = AnomalyDetector(window_size=5)

    for _ in range(4):
        detector.add_value(10.0)

    assert detector.add_value(10.1) is False
    assert detector.add_value(50.0) is True


def test_anomaly_detector_sliding_window_rollover() -> None:
    """Verifies old samples roll out of the fixed-size window cleanly."""
    detector = AnomalyDetector(window_size=3)

    assert detector.add_value(20.0) is False
    assert detector.add_value(20.2) is False
    assert detector.add_value(19.9) is False
    assert detector.add_value(20.1) is False


def test_anomaly_detector_rejects_invalid_window_size() -> None:
    """Ensures non-positive or invalid window sizes fail fast."""
    with pytest.raises((ValueError, TypeError)):
        AnomalyDetector(window_size=0)


def test_multi_gate_validator_confidence_routing() -> None:
    """Asserts validator routes high-confidence frames through and isolates low confidence."""
    validator = MultiGateTelemetryValidator(tolerance=0.90)

    healthy_frame = {"metric_value": 12.5, "confidence_score": 0.98}
    unhealthy_frame = {"metric_value": 12.5, "confidence_score": 0.85}

    assert validator.process_telemetry_frame(healthy_frame) is True
    assert validator.process_telemetry_frame(unhealthy_frame) is False


def test_multi_gate_validator_exact_tolerance_and_malformed_frames() -> None:
    """Verifies exact tolerance boundary and safe rejection of incomplete frames."""
    validator = MultiGateTelemetryValidator(tolerance=0.90)

    boundary_frame = {"metric_value": 10.0, "confidence_score": 0.90}
    assert validator.process_telemetry_frame(boundary_frame) is True

    incomplete_frame = {"metric_value": 10.0}
    assert validator.process_telemetry_frame(incomplete_frame) is False
