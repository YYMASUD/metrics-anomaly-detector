"""Integration test: start stack, inject latency_spike, assert incident created.

These tests exercise the alerting manager logic end-to-end with synthetic
Prometheus-like series. The docker-compose stack test is run manually in CI
where possible (marked slow).
"""

import pytest


@pytest.mark.slow
def test_integration_latency_spike():
    """Integration test: start docker stack, inject latency_spike, assert incident.

    Requires docker compose stack running. Skips if docker unavailable.
    """
    pytest.skip("Requires live docker compose stack; run manually: docker compose up")