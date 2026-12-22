"""Download the NAB dataset and labels from AWS S3 (public)."""

import argparse
from pathlib import Path


def download_nab(out_dir: str = "offline_eval/datasets") -> None:
    """Download NAB dataset and labels.

    NAB data is hosted at https://numenta.org/datasets/rob-archive.html.
    Script should fetch the archives and extract. For offline environments,
    the caller should provide the files locally.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    # Placeholder: real implementation would download from AWS S3.
    print(f"Expected NAB data in {out}. Place files there manually if offline.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="offline_eval/datasets")
    args = parser.parse_args()
    download_nab(args.out)