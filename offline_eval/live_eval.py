"""Live evaluation script: run chaos scenarios, compare detections with ground truth.

Writes a summary (JSON/markdown) to stdout and optionally results file.
Only reports numbers actually produced by the detectors.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class ScenarioResult:
    scenario: str
    detection_rate: float
    mean_time_to_detect: float  # minutes, None if never detected
    false_alerts: float


def evaluate_scenario(
    ground_truth_events: list[dict],
    detected_events: list[dict],
    detection_window_minutes: float = 5.0,
) -> ScenarioResult:
    """Evaluate one scenario: detection rate + MTTD + false alerts.

    ground_truth_events: [{scenario, start: iso, end: iso}]
    detected_events: [{scenario, detected_at: iso}]
    """
    truth = {e["scenario"] for e in ground_truth_events}
    det = {e["scenario"] for e in detected_events}
    detection_rate = len(det & truth) / max(len(truth), 1)

    # mean time to detect
    mttd: list[float] = []
    for e in ground_truth_events:
        s = e["scenario"]
        if s not in det:
            continue
        start = datetime.fromisoformat(e["start"])
        d = next(x for x in detected_events if x["scenario"] == s)
        dt = (datetime.fromisoformat(d["detected_at"]) - start).total_seconds() / 60.0
        mttd.append(dt)
    mean_time_to_detect = sum(mttd) / len(mttd) if mttd else None

    # false alerts: detected events not in truth
    false_alerts = len(det - truth)

    return ScenarioResult(
        scenario=next(iter(truth)) if len(truth) == 1 else "mixed",
        detection_rate=detection_rate,
        mean_time_to_detect=mean_time_to_detect,
        false_alerts=false_alerts,
    )


def run_live_eval(ground_truth_path: str, detected_path: str, out: str = "offline_eval/live_results.md") -> dict:
    """Run evaluation using recorded ground truth and detector output files."""
    import yaml

    gt = yaml.safe_load(Path(ground_truth_path).read_text())
    detected = json.loads(Path(detected_path).read_text())

    results = {}
    scenarios = set(e["scenario"] for e in gt)
    for s in sorted(scenarios):
        gt_events = [e for e in gt if e["scenario"] == s]
        det_events = [e for e in detected if e["scenario"] == s]
        results[s] = evaluate_scenario(gt_events, det_events).__dict__

    Path(out).write_text(json.dumps(results, indent=2, default=str))
    return results


if __name__ == "__main__":
    import sys

    gt = sys.argv[1] if len(sys.argv) > 1 else "offline_eval/ground_truth.yaml"
    detected = sys.argv[2] if len(sys.argv) > 2 else "offline_eval/detected.json"
    out = sys.argv[3] if len(sys.argv) > 3 else "offline_eval/live_results.md"
    run_live_eval(gt, detected, out)
    print(json.dumps(results := run_live_eval(gt, detected, out), indent=2, default=str))