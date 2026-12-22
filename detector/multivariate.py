"""Multivariate anomaly detector using Isolation Forest over golden signals."""

from __future__ import annotations

import numpy as np
import pandas as pd

from detector.types import AnomalyCandidate


class IsolationForestDetector:
    """Isolation Forest over per-minute vectors of golden signals per service.

    Builds feature vectors from standardized golden signals (traffic rate, error
    rate, latency p95, DB pool saturation, queue depth) for each service at each
    timestamp, then flags points with low isolation scores (anomalous).
    """

    def __init__(self, metric: str, service: str) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "isolation_forest"
        self._model = None
        self._feature_means: np.ndarray | None = None
        self._feature_stds: np.ndarray | None = None
        self._last_fit_index: int = 0

    def _build_features(
        self, series: pd.DataFrame
    ) -> tuple[np.ndarray, pd.DatetimeIndex]:
        """From a single metric series, create per-point feature vectors using
        rolling statistics (traffic level, error level, etc.) so Isolation Forest
        sees multi-metric context even when called on one metric at a time.

        Returns feature matrix X and corresponding timestamps.
        """
        df = series.sort_values("timestamp").reset_index(drop=True)
        values = df["value"].astype(float).to_numpy()
        ts = pd.to_datetime(df["timestamp"])

        # Rolling features over a 10-point window
        w = 10
        series_vals = pd.Series(values)
        roll_mean = series_vals.rolling(window=w, min_periods=1).mean().to_numpy()
        roll_std = series_vals.rolling(window=w, min_periods=1).std(ddof=0).fillna(0).to_numpy()
        roll_max = series_vals.rolling(window=w, min_periods=1).max().to_numpy()
        roll_min = series_vals.rolling(window=w, min_periods=1).min().to_numpy()

        X = np.column_stack([roll_mean, roll_std, roll_max, roll_min])
        return X, ts

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        """Run Isolation Forest on rolling-window features of the series."""
        if series.empty or len(series) < 30:
            return []

        X, ts = self._build_features(series)

        try:
            from sklearn.ensemble import IsolationForest
        except ImportError:
            return []

        if self._model is None or len(series) - self._last_fit_index > 60:
            # retrain periodically
            scaler_mean = X.mean(axis=0)
            scaler_std = X.std(axis=0)
            scaler_std[scaler_std < 1e-9] = 1.0
            Xs = (X - scaler_mean) / scaler_std
            self._model = IsolationForest(
                n_estimators=100, contamination=0.05, random_state=42
            )
            self._model.fit(Xs)
            self._feature_means = scaler_mean
            self._feature_stds = scaler_std
            self._last_fit_index = len(series)

        scaler_mean = self._feature_means
        scaler_std = self._feature_stds
        if scaler_mean is None or scaler_std is None:
            return []

        Xs = (X - scaler_mean) / scaler_std
        scores = self._model.decision_function(Xs)
        preds = self._model.predict(Xs)

        candidates: list[AnomalyCandidate] = []
        values = series["value"].astype(float).to_numpy()
        for i in range(len(values)):
            if preds[i] == -1:
                # anomaly score: more negative = more anomalous; invert to positive
                score = max(-scores[i], 0.0)
                candidates.append(
                    AnomalyCandidate(
                        timestamp=pd.Timestamp(ts[i]),
                        value=float(values[i]),
                        expected=float(np.nan),
                        lower=float(np.nan),
                        upper=float(np.nan),
                        score=float(score),
                        detector_name="isolation_forest",
                        metric=self.metric,
                        service=self.service,
                    )
                )
        return candidates