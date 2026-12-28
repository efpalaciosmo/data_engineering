"""Load your exercise code (default) or the reference solution, without copy-pasting imports.

Tests call ``load("04_pyspark_foundations", "transformations.py")``.

- By default this loads ``modules/<module>/exercises/<file>`` -> **your** code.
- With ``DE_TARGET=solutions`` it loads ``solutions/<module>/<file>`` -> the reference solution.

So ``uv run pytest modules/04_pyspark_foundations`` grades your attempt, and
``DE_TARGET=solutions uv run pytest modules/04_pyspark_foundations`` shows what passing looks like.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]


def target() -> str:
    return os.environ.get("DE_TARGET", "exercises")


def path_for(module_dir: str, filename: str) -> Path:
    if target() == "solutions":
        return REPO_ROOT / "solutions" / module_dir / filename
    return REPO_ROOT / "modules" / module_dir / "exercises" / filename


def load(module_dir: str, filename: str) -> ModuleType:
    path = path_for(module_dir, filename)
    if not path.exists():
        raise FileNotFoundError(path)
    name = f"_de_{target()}_{module_dir}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_sql(module_dir: str, filename: str) -> str:
    return path_for(module_dir, filename).read_text()
