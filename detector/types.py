"""Detector types shared across detectors."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class AnomalyCandidate:
    """Output of a detector.

    Attributes:
        timestamp: time of the anomaly
        value: observed value at timestamp
        expected: baseline expected value (NaN if unknown)
        lower: lower bound of expected band (NaN if unknown)
        upper: upper bound of expected band (NaN if unknown)
        score: anomaly score (higher = more anomalous)
        detector_name: name of the detector that produced this candidate
        metric: metric name
        service: service label value
    """

    timestamp: datetime
    value: float
    expected: float
    lower: float
    upper: float
    score: float
    detector_name: str
    metric: str
    service: str