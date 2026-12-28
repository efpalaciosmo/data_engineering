from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class Config:
    raw_dir: str
    lake_dir: str

    @property
    def bronze(self) -> str:
        return f"{self.lake_dir}/bronze/trips"

    @property
    def bronze_manifest(self) -> str:
        return f"{self.lake_dir}/bronze/_manifest"

    @property
    def silver(self) -> str:
        return f"{self.lake_dir}/silver/trips"

    @property
    def quarantine(self) -> str:
        return f"{self.lake_dir}/silver/trips_quarantine"

    @property
    def gold(self) -> str:
        return f"{self.lake_dir}/gold/daily_zone_kpis"


def from_env() -> Config:
    return Config(
        raw_dir=os.environ.get("P1_RAW_DIR", str(REPO / "data/raw/nyc_taxi")),
        lake_dir=os.environ.get("P1_LAKE_DIR", str(REPO / "data/lake/p1")),
    )
