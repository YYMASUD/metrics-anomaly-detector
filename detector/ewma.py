"""EWMA detector with control limits."""

from __future__ import annotations

import pandas as pd

from detector.types import AnomalyCandidate


class EWMAEngine:
    """EWMA baseline with control limits (expected ± k*sigma)."""

    def __init__(self, metric: str, service: str, decay: float = 0.9, k: float = 2.5) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "ewma"
        self.decay = decay
        self.k = k

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        values = series["value"].astype(float).to_numpy()
        if len(values) < 10:
            return []
        alpha = 1.0 - self.decay
        ewma = pd.Series(values).ewm(alpha=alpha, adjust=False).mean().to_numpy()
        # scale from residual spread
        residuals = values - ewma
        scale = float(pd.Series(residuals).std(ddof=0))
        if scale < 1e-9:
            scale = 1.0
        candidates: list[AnomalyCandidate] = []
        for i in range(len(values)):
            val = float(values[i])
            exp = float(ewma[i])
            dev = abs(val - exp)
            score = dev / scale if scale > 0 else 0.0
            if score >= self.k and score >= 2.0:
                candidates.append(
                    AnomalyCandidate(
                        timestamp=pd.Timestamp(series.iloc[i]["timestamp"]),
                        value=val,
                        expected=exp,
                        lower=exp - self.k * scale,
                        upper=exp + self.k * scale,
                        score=score,
                        detector_name="ewma",
                        metric=self.metric,
                        service=self.service,
                    )
                )
        return candidates