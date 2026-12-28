"""Download NYC TLC trip data (public, free) into data/raw/nyc_taxi/.

    uv run python scripts/download_nyc_taxi.py --months 2024-01 2024-02
"""

from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

BASE = "https://d37ci6vzurychx.cloudfront.net/trip-data"
ZONES = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--months", nargs="+", default=["2024-01"])
    p.add_argument("--color", default="yellow", choices=["yellow", "green"])
    p.add_argument("--out", default="data/raw/nyc_taxi")
    args = p.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    targets = [
        (f"{BASE}/{args.color}_tripdata_{m}.parquet", out / f"{args.color}_tripdata_{m}.parquet") for m in args.months
    ]
    targets.append((ZONES, out.parent / "taxi_zone_lookup.csv"))
    for url, path in targets:
        if path.exists():
            print(f"skip {path} (exists)")
            continue
        print(f"get  {url}")
        urllib.request.urlretrieve(url, path)  # noqa: S310 - fixed public URL
    print("done")


if __name__ == "__main__":
    main()
