"""CLI: uv run python -m projects.p1_batch_medallion.pipeline.run --layer all"""

from __future__ import annotations

import argparse
import time

from de_course.spark import get_spark

from . import bronze, gold, silver
from .config import from_env


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--layer", choices=["bronze", "silver", "gold", "all"], default="all")
    args = p.parse_args()
    cfg = from_env()
    spark = get_spark("p1-batch-medallion")
    layers = ["bronze", "silver", "gold"] if args.layer == "all" else [args.layer]
    for layer in layers:
        t0 = time.time()
        result = {"bronze": bronze.run, "silver": silver.run, "gold": gold.run}[layer](spark, cfg)
        print(f"{layer:<7} {result}  ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
