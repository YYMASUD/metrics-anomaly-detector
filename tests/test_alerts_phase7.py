"""Tests for alert manager (Phase 7)."""

from datetime import UTC, datetime, timedelta

from alerts.manager import AlertManager
from detector.types import AnomalyCandidate


def _cand(ts, val=10.0, score=5.0):
    return AnomalyCandidate(
        timestamp=ts,
        value=val,
        expected=5.0,
        lower=0.0,
        upper=10.0,
        score=score,
        detector_name="zscore",
        metric="latency",
        service="api",
    )


def test_alert_manager_basic():
    """Single candidate above min_effect_size produces an incident."""
    now = datetime.now(UTC)
    cands = [_cand(now, 20.0, 5.0)]
    am = AlertManager(duration_m=1, duration_n=1, min_effect_size=0.5)
    incidents = am.process(cands)
    assert len(incidents) == 1
    assert incidents[0].severity in ("low", "medium", "high", "critical")


def test_alert_manager_cooldown():
    """Second process within cooldown window produces no new alert."""
    now = datetime.now(UTC)
    cands = [_cand(now, 20.0, 5.0)]
    am = AlertManager(duration_m=1, duration_n=1, min_effect_size=0.5, cooldown_seconds=300)
    am.process(cands)
    # second call immediately
    incidents2 = am.process(cands)
    assert len(incidents2) == 0


def test_alert_manager_maintenance():
    """Maintenance window suppresses alerts."""
    now = datetime.now(UTC)
    cands = [_cand(now, 20.0, 5.0)]
    window = [(now - timedelta(minutes=1), now + timedelta(minutes=1))]
    am = AlertManager(duration_m=1, duration_n=1, min_effect_size=0.5, maintenance_windows=window)
    incidents = am.process(cands)
    assert len(incidents) == 0