"""Download Colombian open data (datos.gov.co, CC BY-SA 4.0) into data/raw/colombia/.

    uv run python scripts/download_colombia.py                        # every dataset, 100,000 rows each
    uv run python scripts/download_colombia.py trm divipola           # only these
    uv run python scripts/download_colombia.py secop --limit 1000000  # more rows
    uv run python scripts/download_colombia.py secop --since 2019-01-01

The datasets and questions to practise are described in docs/datasets.md.
"""

from __future__ import annotations

import argparse
import csv
import io
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

BASE = "https://www.datos.gov.co/resource"
PAGE = 50_000

# name -> (dataset id, SoQL parameters).
# The SECOP contracts are downloaded with every column, which includes names, ID numbers and bank account
# details of real people. That is personal data (Colombia, Law 1581 of 2012): keep it in data/raw/ (ignored by
# git), do not commit it, paste it into lessons or issues, or share the files.
DATASETS = {
    "secop": ("jbjy-vk9h", {}),  # filtered by --since
    "trm": ("32sa-8pi3", {}),  # exchange rate COP/USD with validity ranges
    "divipola": ("gdxc-w37w", {}),  # DANE municipalities
    "hurto": ("9vha-vh9n", {}),  # theft reports, National Police
    "lluvia": (
        "s54a-sgyg",  # IDEAM rain gauges: hundreds of millions of rows, keep the limit
        {
            "$select": "codigoestacion,codigosensor,fechaobservacion,valorobservado,nombreestacion,"
            "departamento,municipio,latitud,longitud,unidadmedida",
        },
    ),
}


def fetch(dataset: str, params: dict, limit: int, path: Path) -> int:
    rows = 0
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        while rows < limit:
            size = min(PAGE, limit - rows)
            query = urllib.parse.urlencode(params | {"$limit": size, "$offset": rows, "$order": ":id"})
            request = urllib.request.Request(f"{BASE}/{dataset}.csv?{query}", headers={"User-Agent": "de-course"})
            with urllib.request.urlopen(request, timeout=300) as response:  # noqa: S310 - fixed public host
                page = list(csv.reader(io.TextIOWrapper(response, encoding="utf-8")))
            if rows == 0:
                writer.writerow(page[0])
            writer.writerows(page[1:])
            rows += len(page) - 1
            print(f"  {path.name}: {rows:,} rows")
            if len(page) - 1 < size:
                break
    return rows


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="*", help=f"datasets: {', '.join(DATASETS)} (default: all)")
    p.add_argument("--limit", type=int, default=100_000, help="maximum rows per dataset")
    p.add_argument("--since", default="2023-01-01",
                   help="secop: oldest signing date (bank fields are only filled up to 2024)")
    p.add_argument("--out", default="data/raw/colombia")
    args = p.parse_args()
    unknown = set(args.names) - set(DATASETS)
    if unknown:
        p.error(f"unknown datasets: {', '.join(sorted(unknown))}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name in args.names or DATASETS:
        path = out / f"{name}.csv"
        if path.exists():
            print(f"skip {path} (exists)")
            continue
        partial = path.with_suffix(".part")
        dataset, params = DATASETS[name]
        if name == "secop":
            params = params | {"$where": f"fecha_de_firma >= '{date.fromisoformat(args.since).isoformat()}'"}
        fetch(dataset, params, args.limit, partial)
        partial.rename(path)
    print("done")


if __name__ == "__main__":
    main()
