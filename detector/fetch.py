"""Fetch layer: Prometheus query helpers -> pandas series."""

from __future__ import annotations

import pandas as pd


def fetch_series(
    metric: str,
    service: str,
    promql: str | None = None,
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    """Fetch a single metric from Prometheus via HTTP and return a DataFrame.

    Args:
        metric: Prometheus metric name.
        service: label value for the target service.
        promql: optional raw PromQL query; if given, used directly.
        start / end: time ranges to slice results.

    Returns:
        DataFrame with columns [timestamp, value].
    """
    # In production this would call http://prometheus:9090/targets/<service>/metrics/<metric>_<job>_<service>.json
    raise NotImplementedError("Fetch implementation requires running Prometheus; placeholder here.")