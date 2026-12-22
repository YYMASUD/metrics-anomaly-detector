"""Rolling z-score detector."""

from __future__ import annotations

import pandas as pd

from detector.types import AnomalyCandidate


class ZScoreDetector:
    """Rolling z-score detector (trailing window, flag |z| >= 3)."""

    def __init__(self, metric: str, service: str, window: int = 30) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "zscore"
        self.window = window

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        values = series["value"].astype(float).to_numpy()
        if len(values) < 10:
            return []
        candidates: list[AnomalyCandidate] = []
        for i in range(self.window, len(values)):
            window_vals = values[i - self.window : i]
            wmean = float(pd.Series(window_vals).mean())
            wstd = float(pd.Series(window_vals).std(ddof=0))
            if wstd < 1e-9:
                continue
            val = float(values[i])
            dev = abs(val - wmean)
            score = dev / wstd if wstd > 0 else 0.0
            if score >= 3.0:
                candidates.append(
                    AnomalyCandidate(
                        timestamp=pd.Timestamp(series.iloc[i]["timestamp"]),
                        value=val,
                        expected=wmean,
                        lower=wmean - 3 * wstd,
                        upper=wmean + 3 * wstd,
                        score=score,
                        detector_name="zscore",
                        metric=self.metric,
                        service=self.service,
                    )
                )
        return candidates