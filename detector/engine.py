"""Detector engine: runs detectors on metrics, applies filters, creates anomalies."""

from __future__ import annotations

from detector.types import AnomalyCandidate


class DetectorEngine:
    """Orchestrates running configured detectors against fetched metric series.

    For each metric in metrics_config.yaml it:
      1. fetches a series from Prometheus (via fetch layer)
      2. runs each configured detector
      3. applies noise reduction (duration rule, effect size, direction)
      4. returns a list of AnomalyCandidate
    """

    def __init__(self, metric: str, service: str) -> None:
        self.metric = metric
        self.service = service

    def run(
        self,
        series,
        detectors: list | None = None,
    ) -> list[AnomalyCandidate]:
        """Run detectors on a series (DataFrame with [timestamp, value]).

        Args:
            series: DataFrame of samples.
            detectors: list of detector instances implementing detect(series).

        Returns:
            list[AnomalyCandidate] from all detectors.
        """
        if detectors is None:
            detectors = []
        candidates: list[AnomalyCandidate] = []
        for det in detectors:
            try:
                cands = det.detect(series)
                candidates.extend(cands)
            except Exception as exc:
                # detector failures must not crash the whole engine
                print(f"[engine] detector {getattr(det, 'detector_name', '?')} failed: {exc}")
        return candidates