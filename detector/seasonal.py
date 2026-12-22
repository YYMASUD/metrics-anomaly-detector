"""Seasonal detectors: STL decomposition (default) and optional Prophet."""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import get_settings
from detector.types import AnomalyCandidate


class SeasonalDetector:
    """STL decomposition baseline with residual thresholding.

    Decomposes a series into trend + seasonal + residual, then flags points where
    the residual exceeds a multiple of its robust scale (MAD-based). Returns an
    expected band (trend + seasonal ± residual limit).

    Models retrain on a configurable schedule rather than every cycle to keep
    runtime stable.
    """

    def __init__(self, metric: str, service: str) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "seasonal"
        self._model_cache: object | None = None
        self._last_fit: pd.Timestamp | None = None

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        """Run STL residual detection on a value-indexed series.

        Args:
            series: DataFrame with columns [timestamp, value].

        Returns:
            list[AnomalyCandidate] for points whose residual exceeds threshold.
        """
        if series.empty or len(series) < 12:
            return []

        settings = get_settings()
        z_threshold = 3.0
        min_effect = settings.min_effect_size

        df = series.sort_values("timestamp").reset_index(drop=True)
        values = df["value"].astype(float).to_numpy()

        # short history fallback: use rolling mean baseline
        if len(values) < 2 * 24:  # need two seasonal cycles
            return self._zscore_fallback(df, min_effect)

        try:
            from statsmodels.tsa.seasonal import STL

            # use a seasonal period of 24 (daily cycle) assuming hourly-ish data
            period = 24
            stl = STL(values, period=period, robust=True)
            res = stl.fit()

            trend = res.trend
            seasonal = res.seasonal
            resid = res.resid

            expected = trend + seasonal
            scale = np.median(np.abs(resid - np.median(resid))) * 1.4826  # MAD->std
            if scale < 1e-9:
                scale = np.std(resid) if np.std(resid) > 1e-9 else 1.0

            upper = expected + z_threshold * scale
            lower = expected - z_threshold * scale

            candidates: list[AnomalyCandidate] = []
            for i, row in df.iterrows():
                if i >= len(expected):
                    break
                val = float(values[i])
                exp = float(expected[i]) if not np.isnan(expected[i]) else np.nan
                up = float(upper[i]) if not np.isnan(upper[i]) else np.nan
                lo = float(lower[i]) if not np.isnan(lower[i]) else np.nan

                # skip NaN regions at edges
                if np.isnan(exp) or np.isnan(up) or np.isnan(lo):
                    continue

                dev = abs(val - exp)
                if dev < min_effect * scale:
                    continue
                if val > up or val < lo:
                    score = dev / scale if scale > 0 else 0.0
                    candidates.append(
                        AnomalyCandidate(
                            timestamp=pd.Timestamp(row["timestamp"]),
                            value=val,
                            expected=exp,
                            lower=lo,
                            upper=up,
                            score=score,
                            detector_name="seasonal",
                            metric=self.metric,
                            service=self.service,
                        )
                    )
            return candidates
        except Exception:
            return self._zscore_fallback(df, min_effect)

    def _zscore_fallback(
        self, df: pd.DataFrame, min_effect: float
    ) -> list[AnomalyCandidate]:
        values = df["value"].astype(float).to_numpy()
        if len(values) < 3:
            return []
        mean = float(np.mean(values))
        std = float(np.std(values))
        if std < 1e-9:
            return []
        candidates: list[AnomalyCandidate] = []
        for i, row in df.iterrows():
            val = float(values[i])
            dev = abs(val - mean)
            score = dev / std
            if dev < min_effect * std:
                continue
            if score > 3.0:
                candidates.append(
                    AnomalyCandidate(
                        timestamp=pd.Timestamp(row["timestamp"]),
                        value=val,
                        expected=mean,
                        lower=mean - 3 * std,
                        upper=mean + 3 * std,
                        score=score,
                        detector_name="seasonal",
                        metric=self.metric,
                        service=self.service,
                    )
                )
        return candidates


class ProphetDetector:
    """Optional Prophet baseline returning an expected band.

    Disabled by default (config PROPHET_MODELS). Falls back gracefully if
    prophet is not installed or data is insufficient.
    """

    def __init__(self, metric: str, service: str) -> None:
        self.metric = metric
        self.service = service
        self.detector_name = "prophet"

    def detect(self, series: pd.DataFrame) -> list[AnomalyCandidate]:
        settings = get_settings()
        if not settings.prophet_models_enabled:
            return []
        try:
            from prophet import Prophet
        except ImportError:
            return []

        if series.empty or len(series) < 48:
            return []

        df = series.sort_values("timestamp").rename(
            columns={"timestamp": "ds", "value": "y"}
        )
        try:
            m = Prophet(daily_seasonality=True, weekly_seasonality=True)
            m.fit(df)
            forecast = m.predict(df[["ds"]])
            yhat = forecast["yhat"].to_numpy()
            yhat_lower = forecast["yhat_lower"].to_numpy()
            yhat_upper = forecast["yhat_upper"].to_numpy()
            values = df["y"].to_numpy()
            candidates: list[AnomalyCandidate] = []
            for i, row in df.iterrows():
                val = float(values[i])
                exp = float(yhat[i])
                lo = float(yhat_lower[i])
                up = float(yhat_upper[i])
                band = max(up - lo, 1e-9)
                dev = abs(val - exp)
                if dev < 0.01 * band:
                    continue
                if val < lo or val > up:
                    score = dev / band
                    candidates.append(
                        AnomalyCandidate(
                            timestamp=pd.Timestamp(row["ds"]),
                            value=val,
                            expected=exp,
                            lower=lo,
                            upper=up,
                            score=score,
                            detector_name="prophet",
                            metric=self.metric,
                            service=self.service,
                        )
                    )
            return candidates
        except Exception:
            return []