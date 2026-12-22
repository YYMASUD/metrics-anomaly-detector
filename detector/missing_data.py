"""Missing data detector: flags series with gaps longer than threshold."""

from __future__ import annotations

import pandas as pd

from config import get_settings
from detector.types import AnomalyCandidate


class MissingDataDetector:
    """Alerts when a series stops producing samples for N intervals.

    Detects gaps between consecutive samples larger than
    missing_data_threshold * inferred interval.
    """

    def __init__(self, metric: str, service: str) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "missing_data"

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        settings = get_settings()
        threshold = settings.missing_data_threshold
        if series.empty:
            return []

        df = series.sort_values("timestamp").reset_index(drop=True)
        ts = pd.to_datetime(df["timestamp"])
        diffs = ts.diff().dropna()
        if diffs.empty:
            return []
        interval = diffs.median()
        if interval.total_seconds() <= 0:
            interval = pd.Timedelta(minutes=15)
        candidates: list[AnomalyCandidate] = []
        for i in range(1, len(ts)):
            gap = ts.iloc[i] - ts.iloc[i - 1]
            if gap >= threshold * interval:
                val = float(df.iloc[i]["value"]) if not df.empty else float("nan")
                candidates.append(
                    AnomalyCandidate(
                        timestamp=pd.Timestamp(ts.iloc[i]),
                        value=val,
                        expected=float("nan"),
                        lower=float("nan"),
                        upper=float("nan"),
                        score=float(gap.total_seconds() / max(interval.total_seconds(), 1)),
                        detector_name="missing_data",
                        metric=self.metric,
                        service=self.service,
                    )
                )
        return candidates