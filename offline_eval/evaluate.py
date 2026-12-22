"""Offline evaluation against NAB dataset.

Reports precision/recall/F1 using event-based matching window, plus mean
detection delay. Writes results.md (generated, never hand-written).
"""

import argparse
import json
from pathlib import Path


def evaluate(series_path: str, labels_path: str, method: str = "zscore") -> dict:
    """Placeholder for evaluation logic.

    This function must be implemented after the detector modules are loaded
    from the main codebase. Returns a dict with metric/event results.
    """
    raise NotImplementedError("Evaluation requires the detector implementations")


def write_results(results: dict, out_path: str = "offline_eval/results.md") -> None:
    """Write evaluation results to a markdown file."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--series", required=True)
    parser.add_argument("--labels", required=True)
    parser.add_argument("--method", default="zscore")
    parser.add_argument("--out", default="offline_eval/results.md")
    args = parser.parse_args()
    res = evaluate(args.series, args.labels, args.method)
    write_results(res, args.out)
    print(json.dumps(res, indent=2, default=str))