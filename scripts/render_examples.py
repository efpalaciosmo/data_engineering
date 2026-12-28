"""Run the examples in the lesson pages and paste their real output under each one.

Every lesson shows a query and the table it returns. Writing those tables by hand drifts out of
date, so lessons mark runnable blocks and this script fills in the results:

    ```sql run              -> executed in a fresh DuckDB loaded with the page's seed file
    ```python run           -> executed with exec(); printed output is captured

The result goes between ``<!-- result -->`` and ``<!-- /result -->`` right after the block.
A page chooses its seed with a comment anywhere in the file:

    <!-- seed: modules/01_sql_for_data_engineering/data/retail.sql -->

A ```` ```sql setup ```` block (for example ``CREATE VIEW daily AS ...``) runs after the seed, before
every SQL example on that page, so later examples can use what it creates. It shows no result.

Python blocks on one page share a namespace. A page with ``<!-- spark -->`` also gets ``spark``, a
SparkSession: Krishiv (fast, no JVM) when it is installed, else local Spark. Set ``DE_ENGINE`` to choose.
Lessons only show output that both engines print the same way (``show()``, ``collect()``, schemas).

A page with ``<!-- delta -->`` gets ``spark`` with Delta Lake on the JVM engine (Java 17 or 21; without
it, run inside the container: ``make box CMD="make docs"``). Those pages run in a second process,
because one process cannot hold both engines. ``--delta skip`` leaves them out, ``--delta only``
runs just them.

Usage:
    uv run python scripts/render_examples.py                 # re-render every lesson
    uv run python scripts/render_examples.py path/to/page.md # one page
    uv run python scripts/render_examples.py --check         # fail if any page is out of date (CI)
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import re
import subprocess
import sys
import types
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCK = re.compile(
    r"(?P<fence>```(?P<lang>sql|python) run\n(?P<code>.*?)```\n)"
    r"(?:\n?<!-- result -->\n.*?<!-- /result -->\n)?",
    re.S,
)
SEED = re.compile(r"<!-- seed: (?P<path>\S+) -->")
SETUP = re.compile(r"```sql setup\n(?P<code>.*?)```", re.S)
SPARK_PAGE = "<!-- spark -->"
DELTA_PAGE = "<!-- delta -->"
MAX_ROWS = 20
_SPARK = None


def spark_session():
    """One session for every Spark page of the run (Krishiv when installed: no JVM, starts fast)."""
    global _SPARK
    if _SPARK is None:
        if "DE_ENGINE" not in os.environ:
            try:
                import krishiv  # noqa: F401

                os.environ["DE_ENGINE"] = "krishiv"
            except ImportError:
                pass
        from de_course.spark import get_spark

        _SPARK = get_spark("lessons", delta=False)
    return _SPARK


def delta_session():
    global _SPARK
    if _SPARK is None:
        os.environ["DE_ENGINE"] = "spark"
        from de_course.spark import get_spark

        _SPARK = get_spark("lessons")
    return _SPARK


def fmt(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, Decimal):
        return f"{v:.2f}"
    if isinstance(v, float):
        return f"{v:.4g}" if abs(v) < 1e-3 or abs(v) >= 1e6 else f"{round(v, 4)}"
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(columns: list[str], rows: list[tuple]) -> str:
    out = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    for r in rows[:MAX_ROWS]:
        out.append("| " + " | ".join(fmt(v) for v in r) + " |")
    if len(rows) > MAX_ROWS:
        out.append(f"\n*... {len(rows) - MAX_ROWS} more rows ({len(rows)} total)*")
    else:
        out.append(f"\n*{len(rows)} row{'s' if len(rows) != 1 else ''}*")
    return "\n".join(out)


def run_sql(code: str, seed: str | None, setup: str = "") -> str:
    import duckdb

    con = duckdb.connect()
    if seed:
        con.execute((ROOT / seed).read_text())
    if setup:
        con.execute(setup)
    try:
        statements = [s for s in duckdb.extract_statements(code)]
        cur = None
        for st in statements:
            cur = con.execute(st)
        if cur is None or cur.description is None:
            return "*(statement ran, no rows returned)*"
        cols = [d[0] for d in cur.description]
        return table(cols, cur.fetchall())
    except duckdb.Error as e:  # lessons show errors on purpose sometimes
        return f"```text\nError: {str(e).splitlines()[0]}\n```"


def run_python(code: str, ns: dict) -> str:
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, "<lesson>", "exec"), ns)
    except Exception as e:  # noqa: BLE001 - shown to the reader
        buf.write(f"{type(e).__name__}: {e}\n")
    text = buf.getvalue().rstrip()
    return f"```text\n{text}\n```" if text else ""


def render(path: Path) -> str:
    text = path.read_text()
    m = SEED.search(text)
    seed = m.group("path") if m else None
    setup = "\n".join(s.group("code") for s in SETUP.finditer(text))
    lesson = types.ModuleType("__lesson__")  # a real module, so dataclasses and pickling work
    sys.modules["__lesson__"] = lesson
    ns: dict = lesson.__dict__
    if DELTA_PAGE in text:
        ns["spark"] = delta_session()
    elif SPARK_PAGE in text:
        ns["spark"] = spark_session()

    def repl(match: re.Match) -> str:
        code = match.group("code")
        result = run_sql(code, seed, setup) if match.group("lang") == "sql" else run_python(code, ns)
        if not result:  # setup code that prints nothing: no result box
            return match.group("fence")
        return f"{match.group('fence')}\n<!-- result -->\n{result}\n<!-- /result -->\n"

    return BLOCK.sub(repl, text)


def pages(args: list[str]) -> list[Path]:
    if args:
        return [Path(a).resolve() for a in args]
    return sorted(p for p in ROOT.glob("modules/*/lessons/*.md"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--delta", choices=["include", "skip", "only"], default="include", help="pages that need the JVM")
    a = ap.parse_args()
    stale = []
    todo = pages(a.paths)
    delta = [p for p in todo if DELTA_PAGE in p.read_text()]
    others = [p for p in todo if p not in delta]
    status = 0
    if a.delta == "skip":
        todo = others
    elif a.delta == "only":
        todo = delta
    elif delta and others:
        flags = ["--check"] if a.check else []
        status = subprocess.run([sys.executable, __file__, *flags, *map(str, delta)]).returncode
        todo = others
    for p in todo:
        new = render(p)
        if new != p.read_text():
            if a.check:
                stale.append(p.relative_to(ROOT))
            else:
                p.write_text(new)
                print(f"rendered {p.relative_to(ROOT)}")
    if _SPARK is not None:
        from de_course.spark import stop_spark

        stop_spark(_SPARK)
    if stale:
        print("Out of date (run `make docs`):", *stale, sep="\n  ")
        return 1
    return status


if __name__ == "__main__":
    sys.exit(main())
