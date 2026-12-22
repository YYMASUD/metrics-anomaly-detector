"""Metrics configuration: which metrics to monitor, PromQL, thresholds, direction.

Adding a new metric requires only this config change.
"""

from pathlib import Path
from typing import Any

import yaml

METRICS_CONFIG_PATH = Path(__file__).parent / "metrics_config.yaml"

DEFAULT_METRICS_CONFIG: dict[str, Any] = {
    "metrics": [
        {
            "name": "http_request_duration_seconds",
            "promql": 'histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))',
            "service": "payment",
            "direction": "up",
            "min_effect_size": 0.5,
            "detectors": ["zscore", "ewma", "seasonal", "changepoint"],
            "severity": {
                "low": "warning",
                "medium": "info",
                "high": "critical",
                "critical": "emergency",
            },
        }
    ]
}


def load_metrics_config(path: str | None = None) -> dict[str, Any]:
    """Load metrics_config.yaml if present, else return defaults."""
    p = Path(path) if path else METRICS_CONFIG_PATH
    if p.exists():
        with open(p) as f:
            return yaml.safe_load(f)
    return DEFAULT_METRICS_CONFIG


def get_metric_config(metric_name: str) -> dict | None:
    """Return config for a metric by name."""
    cfg = load_metrics_config()
    for m in cfg.get("metrics", []):
        if m["name"] == metric_name:
            return m
    return None


if __name__ == "__main__":
    print(load_metrics_config())