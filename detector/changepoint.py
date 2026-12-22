"""Change-point detection using ruptures (PELT) for level shifts."""

from __future__ import annotations

import numpy as np
import pandas as pd

from detector.types import AnomalyCandidate


class ChangePointDetector:
    """Detects level shifts via PELT change-point detection on a recent window.

    Reports the change time as the anomaly. Falls back to a simple level-shift
    check if ruptures is unavailable.
    """

    def __init__(self, metric: str, service: str) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "changepoint"

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        if series.empty or len(series) < 10:
            return []

        values = series["value"].astype(float).to_numpy()
        try:
            import ruptures as rpt
        except ImportError:
            return self._simple_level_shift(series, 3.0)

        # use last ~200 points or all if fewer
        window = values[-200:] if len(values) > 200 else values
        algo = rpt.Pelt(model="l2", min_size=10, jump=1)
        result = algo.fit_predict(window)
        change_points = result[:-1]  # exclude final boundary
        candidates: list[AnomalyCandidate] = []
        baseline = float(np.mean(window)) if len(window) else 0.0
        scale = float(np.std(window)) if len(window) else 1.0
        if scale < 1e-9:
            scale = 1.0
        for cp in change_points:
            idx = len(values) - len(window) + cp
            if idx < 0 or idx >= len(values):
                continue
            val = float(values[idx])
            dev = abs(val - baseline)
            if dev < 3.0 * scale:  # min_effect_size default
                continue
            candidates.append(
                AnomalyCandidate(
                    timestamp=pd.Timestamp(series.iloc[idx]["timestamp"]),
                    value=val,
                    expected=baseline,
                    lower=baseline - 3 * scale,
                    upper=baseline + 3 * scale,
                    score=dev / scale,
                    detector_name="changepoint",
                    metric=self.metric,
                    service=self.service,
                )
            )
        return candidates

    def _simple_level_shift(self, series: pd.DataFrame, min_effect: float) -> list[AnomalyCandidate]:
        values = series["value"].astype(float).to_numpy()
        if len(values) < 6:
            return []
        prior = values[:-1]
        last = values[-1]
        base = float(np.mean(prior))
        scale = float(np.std(prior))
        if scale < 1e-9:
            return []
        dev = abs(last - base)
        if dev < min_effect * scale:
            return []
        score = dev / scale
        return [
            AnomalyCandidate(
                timestamp=pd.Timestamp(series.iloc[-1]["timestamp"]),
                value=last,
                expected=base,
                lower=base - 3 * scale,
                upper=base + 3 * scale,
                score=score,
                detector_name="changepoint",
                metric=self.metric,
                service=self.service,
            )
        ]