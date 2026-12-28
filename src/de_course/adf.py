"""A small local runner for Azure Data Factory / Fabric pipeline JSON, on DuckDB.

It is a teaching subset, not ADF: it runs the control flow, the expression language and the
failure rules that matter in interviews, so you can practise writing pipelines without a cloud.

Supported activities: Copy, Lookup, SqlServerStoredProcedure, ForEach, IfCondition, Switch,
SetVariable, AppendVariable, Filter, ExecutePipeline, Fail, Wait. Both "datasets" and "linked
services" are reduced to one DuckDB database: a sink table is ``outputs[0].parameters.table``.

    python -m de_course.adf modules/17_data_factory/exercises/easy/e01_copy_new_orders.json
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
LOOKUP_MAX_ROWS = 5000


class PipelineError(Exception):
    """The pipeline definition is invalid: ADF would reject it before running."""


# ---------------------------------------------------------------------------- expressions

TOKEN = re.compile(
    r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<num>-?\d+(?:\.\d+)?)|(?P<name>[A-Za-z_]\w*)|(?P<op>\?\.|[().,\[\]]))"
)


def _tokens(text: str) -> list[tuple[str, str]]:
    out, pos = [], 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise PipelineError(f"cannot read the expression at: {text[pos:]!r}")
        out.append((m.lastgroup, m.group(m.lastgroup)))
        pos = m.end()
    return out


def _format_datetime(value: str, fmt: str = "yyyy-MM-ddTHH:mm:ss") -> str:
    moment = datetime.fromisoformat(str(value).replace("Z", ""))
    for net, py in (("yyyy", "%Y"), ("MM", "%m"), ("dd", "%d"), ("HH", "%H"), ("mm", "%M"), ("ss", "%S")):
        fmt = fmt.replace(net, py)
    return moment.strftime(fmt)


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "True" if value else "False"
    return json.dumps(value) if isinstance(value, (dict, list)) else str(value)


FUNCTIONS = {
    "concat": lambda *a: "".join(_text(x) for x in a),
    "equals": lambda a, b: a == b,
    "greater": lambda a, b: a > b,
    "greaterOrEquals": lambda a, b: a >= b,
    "less": lambda a, b: a < b,
    "lessOrEquals": lambda a, b: a <= b,
    "and": lambda a, b: bool(a and b),
    "or": lambda a, b: bool(a or b),
    "not": lambda a: not a,
    "if": lambda c, a, b: a if c else b,
    "coalesce": lambda *a: next((x for x in a if x is not None), None),
    "length": len,
    "empty": lambda a: not a,
    "contains": lambda a, b: b in a,
    "string": _text,
    "int": int,
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "toUpper": lambda a: a.upper(),
    "toLower": lambda a: a.lower(),
    "replace": lambda a, b, c: a.replace(b, c),
    "split": lambda a, b: a.split(b),
    "createArray": lambda *a: list(a),
    "formatDateTime": _format_datetime,
    "addDays": lambda v, n, *f: _format_datetime((datetime.fromisoformat(v) + timedelta(days=n)).isoformat(), *f),
}


class _Parser:
    def __init__(self, text: str, context: dict):
        self.tokens, self.i, self.context = _tokens(text), 0, context

    def peek(self) -> str | None:
        return self.tokens[self.i][1] if self.i < len(self.tokens) else None

    def take(self, expected: str | None = None) -> tuple[str, str]:
        if self.i >= len(self.tokens) or (expected and self.tokens[self.i][1] != expected):
            raise PipelineError(f"expression: expected {expected or 'a value'}, found {self.peek()!r}")
        self.i += 1
        return self.tokens[self.i - 1]

    def value(self):
        kind, token = self.take()
        if kind == "str":
            result = token[1:-1].replace("''", "'")
        elif kind == "num":
            result = float(token) if "." in token else int(token)
        elif kind == "name" and token in ("true", "false", "null"):
            result = {"true": True, "false": False, "null": None}[token]
        elif kind == "name":
            self.take("(")
            args = []
            while self.peek() != ")":
                args.append(self.value())
                if self.peek() == ",":
                    self.take(",")
            self.take(")")
            result = self.call(token, args)
        else:
            raise PipelineError(f"expression: unexpected {token!r}")
        while self.peek() in (".", "?.", "["):
            op = self.take()[1]
            if op == "[":
                key = self.value()
                self.take("]")
            else:
                key = self.take()[1]
            try:
                result = result[key]
            except (KeyError, IndexError, TypeError):
                if op != "?.":
                    raise PipelineError(f"expression: there is no property {key!r} here") from None
                result = None
        return result

    def call(self, name: str, args: list):
        c = self.context
        if name == "pipeline":
            return {"parameters": c["parameters"], "RunId": c["run_id"], "Pipeline": c["pipeline"]}
        if name == "variables":
            return c["variables"][args[0]]
        if name == "activity":
            if args[0] not in c["activities"]:
                raise PipelineError(f"activity('{args[0]}') has not run yet: add it to dependsOn")
            return c["activities"][args[0]]
        if name == "item":
            if "item" not in c:
                raise PipelineError("item() only works inside ForEach or Filter")
            return c["item"]
        if name == "utcNow":
            return _format_datetime(c["now"].isoformat(), *args)
        if name not in FUNCTIONS:
            raise PipelineError(f"unknown function {name}()")
        return FUNCTIONS[name](*args)


def evaluate(value, context: dict):
    """Resolve dynamic content: ``@expression``, ``text @{expression} text`` or a plain value."""
    if isinstance(value, dict):
        if value.get("type") == "Expression":
            return evaluate(value["value"], context)
        return {k: evaluate(v, context) for k, v in value.items()}
    if isinstance(value, list):
        return [evaluate(v, context) for v in value]
    if not isinstance(value, str):
        return value
    if value.startswith("@@"):
        return value[1:]
    if value.startswith("@") and not value.startswith("@{"):
        parser = _Parser(value[1:], context)
        result = parser.value()
        if parser.peek() is not None:
            raise PipelineError(f"expression: unexpected {parser.peek()!r} in {value!r}")
        return result
    # String interpolation. The braces inside quoted strings do not close the expression.
    return re.sub(r"@\{((?:'[^']*'|[^}'])*)\}", lambda m: _text(evaluate("@" + m.group(1), context)), value)


# ---------------------------------------------------------------------------- running


@dataclass
class ActivityRun:
    name: str
    status: str  # Succeeded | Failed | Skipped
    output: dict = field(default_factory=dict)
    error: str = ""
    attempts: int = 0


@dataclass
class Run:
    status: str
    activities: list[ActivityRun]
    variables: dict

    def activity(self, name: str) -> list[ActivityRun]:
        return [a for a in self.activities if a.name == name]

    def statuses(self) -> dict[str, str]:
        return {a.name: a.status for a in self.activities}


def _plain(v):
    if isinstance(v, datetime):
        return v.isoformat()
    if isinstance(v, date):
        return v.isoformat()
    return float(v) if isinstance(v, Decimal) else v


def _log(con, p: dict) -> None:
    con.execute("INSERT INTO etl_log VALUES (?, ?, ?)", [p["pipeline_name"], p["activity_name"], p["message"]])


def _set_watermark(con, p: dict) -> None:
    con.execute("UPDATE ctl_watermark SET watermark = ? WHERE table_name = ?", [p["watermark"], p["table_name"]])


class Runner:
    def __init__(self, con: duckdb.DuckDBPyConnection, pipelines: dict[str, dict] | None = None,
                 now: datetime = datetime(2024, 6, 1, 2, 0)):
        self.con, self.pipelines, self.now = con, pipelines or {}, now
        self.procedures = {"usp_log": _log, "usp_set_watermark": _set_watermark}
        self.faults: dict[str, int] = {}  # activity name -> how many attempts fail (to test retries)

    def query(self, sql: str) -> list[dict]:
        cur = self.con.execute(sql)
        columns = [d[0] for d in cur.description]
        return [{c: _plain(v) for c, v in zip(columns, row, strict=True)} for row in cur.fetchall()]

    def run(self, definition: dict, parameters: dict | None = None) -> Run:
        props = definition["properties"]
        declared = props.get("parameters", {})
        unknown = set(parameters or {}) - set(declared)
        if unknown:
            raise PipelineError(f"unknown pipeline parameters: {sorted(unknown)}")
        values = {k: v.get("defaultValue") for k, v in declared.items()} | (parameters or {})
        variables = {k: v.get("defaultValue", [] if v.get("type") == "Array" else "")
                     for k, v in props.get("variables", {}).items()}
        context = {"parameters": values, "variables": variables, "activities": {}, "now": self.now,
                   "pipeline": definition["name"], "run_id": f"run-{definition['name']}"}
        log: list[ActivityRun] = []
        status = self._block(props["activities"], context, log, inside=())
        return Run(status, log, variables)

    def _block(self, activities: list[dict], context: dict, log: list, inside: tuple) -> str:
        """Run a list of activities following dependsOn, and apply ADF's success rule."""
        names = [a["name"] for a in activities]
        if len(set(names)) != len(names):
            raise PipelineError(f"duplicate activity names: {names}")
        status: dict[str, str] = {}
        pending = list(activities)
        while pending:
            ready = next((a for a in pending if all(d["activity"] in status for d in a.get("dependsOn", []))), None)
            if ready is None:
                stuck = [a["name"] for a in pending]
                raise PipelineError(f"dependsOn has a cycle or names an unknown activity: {stuck}")
            pending.remove(ready)
            met = all(
                any(status[d["activity"]] == c or (c == "Completed" and status[d["activity"]] != "Skipped")
                    for c in d["dependencyConditions"])
                for d in ready.get("dependsOn", [])
            )
            run = self._activity(ready, context, log, inside) if met else ActivityRun(ready["name"], "Skipped")
            status[ready["name"]] = run.status
            context["activities"][ready["name"]] = {
                "output": run.output, "Status": run.status, "error": {"message": run.error}}
            log.append(run)

        # ADF: the pipeline succeeds only if every leaf succeeded; a skipped leaf is judged by its parents.
        parents = {a["name"]: [d["activity"] for d in a.get("dependsOn", [])] for a in activities}
        used = {p for ps in parents.values() for p in ps}
        judge, seen = [n for n in names if n not in used], []
        while judge:
            name = judge.pop()
            if status[name] == "Skipped":
                judge += parents[name]
            else:
                seen.append(status[name])
        return "Failed" if "Failed" in seen else "Succeeded"

    def _activity(self, activity: dict, context: dict, log: list, inside: tuple) -> ActivityRun:
        name, kind = activity["name"], activity["type"]
        handler = getattr(self, f"_do_{kind}", None)
        if handler is None:
            raise PipelineError(f"{name}: activity type {kind!r} is not supported")
        retries = activity.get("policy", {}).get("retry", 0)
        run = ActivityRun(name, "Failed")
        while run.attempts <= retries:
            run.attempts += 1
            try:
                if self.faults.get(name, 0) > 0:
                    self.faults[name] -= 1
                    raise RuntimeError("simulated transient error")
                run.output = handler(activity.get("typeProperties", {}), activity, context, log, inside) or {}
                run.status, run.error = "Succeeded", ""
                break
            except PipelineError:
                raise
            except Exception as error:  # noqa: BLE001 - an activity failure, like in ADF
                run.error = str(error)
        return run

    # ------------------------------------------------------------ data activities

    def _do_Lookup(self, tp, activity, context, log, inside):
        query = evaluate(tp["source"].get("sqlReaderQuery") or tp["source"].get("query"), context)
        rows = self.query(query)[:LOOKUP_MAX_ROWS]
        if tp.get("firstRowOnly", True):
            return {"firstRow": rows[0]} if rows else {}
        return {"count": len(rows), "value": rows}

    def _do_Copy(self, tp, activity, context, log, inside):
        source = tp["source"].get("sqlReaderQuery") or tp["source"].get("query")
        sink = evaluate(tp.get("sink", {}), context)
        try:
            table = evaluate(activity["outputs"][0]["parameters"]["table"], context)
        except (KeyError, IndexError):
            raise PipelineError(f"{activity['name']}: set the sink table in outputs[0].parameters.table") from None
        if not re.fullmatch(r"[A-Za-z_]\w*", str(table)):
            raise RuntimeError(f"not a table name: {table!r}")
        source = evaluate(source, context)
        self.con.execute("BEGIN")
        try:
            if sink.get("preCopyScript"):
                self.con.execute(sink["preCopyScript"])
            self.con.execute(f"CREATE OR REPLACE TEMP TABLE _copy AS {source}")
            read = self.con.execute("SELECT count(*) FROM _copy").fetchone()[0]
            exists = self.con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = ?",
                                      [table]).fetchone()[0]
            if not exists:
                if sink.get("tableOption") != "autoCreate":
                    raise RuntimeError(f"table {table} does not exist (sink.tableOption: autoCreate creates it)")
                self.con.execute(f"CREATE TABLE {table} AS SELECT * FROM _copy LIMIT 0")
            behavior = sink.get("writeBehavior", "insert")
            if behavior == "upsert":
                keys = sink.get("upsertSettings", {}).get("keys")
                if not keys:
                    raise PipelineError(f"{activity['name']}: upsert needs sink.upsertSettings.keys")
                match = " AND ".join(f"{table}.{k} IS NOT DISTINCT FROM _copy.{k}" for k in keys)
                self.con.execute(f"DELETE FROM {table} USING _copy WHERE {match}")
            elif behavior != "insert":
                raise PipelineError(f"{activity['name']}: writeBehavior {behavior!r} is not supported")
            self.con.execute(f"INSERT INTO {table} BY NAME SELECT * FROM _copy")
            self.con.execute("COMMIT")
        except Exception:
            self.con.execute("ROLLBACK")
            raise
        return {"rowsRead": read, "rowsCopied": read}

    def _do_SqlServerStoredProcedure(self, tp, activity, context, log, inside):
        procedure = self.procedures.get(tp["storedProcedureName"])
        if procedure is None:
            raise RuntimeError(f"no stored procedure {tp['storedProcedureName']!r}")
        params = {k: evaluate(v["value"], context) for k, v in tp.get("storedProcedureParameters", {}).items()}
        procedure(self.con, params)

    # ------------------------------------------------------------ control flow

    def _child(self, activities, context, log, inside, **extra):
        child = context | {"activities": dict(context["activities"])} | extra
        return self._block(activities, child, log, inside)

    def _do_ForEach(self, tp, activity, context, log, inside):
        if "ForEach" in inside:
            raise PipelineError("ForEach cannot be nested: call a child pipeline with ExecutePipeline")
        items = evaluate(tp["items"], context)
        if not isinstance(items, list):
            raise RuntimeError("ForEach items must be an array")
        sequential = tp.get("isSequential", False)
        if tp.get("batchCount", 20) > 50:
            raise PipelineError("batchCount can be at most 50")
        mark = inside + ("ForEach",) + (() if sequential else ("parallel",))
        failed = [i for i in items
                  if self._child(tp["activities"], context, log, mark, item=i) == "Failed"]
        if failed:
            raise RuntimeError(f"{len(failed)} of {len(items)} iterations failed")
        return {"count": len(items)}

    def _branch(self, activities, context, log, inside, what):
        if self._child(activities, context, log, inside) == "Failed":
            raise RuntimeError(f"an activity inside the {what} failed")

    def _do_IfCondition(self, tp, activity, context, log, inside):
        result = bool(evaluate(tp["expression"], context))
        self._branch(tp.get("ifTrueActivities" if result else "ifFalseActivities", []), context, log, inside, "If")
        return {"expression": result}

    def _do_Switch(self, tp, activity, context, log, inside):
        value = evaluate(tp["on"], context)
        chosen = next((c["activities"] for c in tp.get("cases", []) if c["value"] == value),
                      tp.get("defaultActivities", []))
        self._branch(chosen, context, log, inside, "Switch")
        return {"on": value}

    def _set(self, tp, context, inside, value):
        if "parallel" in inside:
            raise PipelineError("variables are global to the pipeline: do not set them in a parallel ForEach")
        name = tp["variableName"]
        if name not in context["variables"]:
            raise PipelineError(f"variable {name!r} is not declared in properties.variables")
        context["variables"][name] = value

    def _do_SetVariable(self, tp, activity, context, log, inside):
        self._set(tp, context, inside, evaluate(tp["value"], context))

    def _do_AppendVariable(self, tp, activity, context, log, inside):
        current = context["variables"].get(tp["variableName"], [])
        self._set(tp, context, inside, [*current, evaluate(tp["value"], context)])

    def _do_Filter(self, tp, activity, context, log, inside):
        items = evaluate(tp["items"], context)
        value = [i for i in items if evaluate(tp["condition"], context | {"item": i})]
        return {"ItemsCount": len(items), "FilteredItemsCount": len(value), "value": value}

    def _do_ExecutePipeline(self, tp, activity, context, log, inside):
        name = tp["pipeline"]["referenceName"]
        if name not in self.pipelines:
            raise RuntimeError(f"no pipeline named {name!r}")
        child = self.run(self.pipelines[name], evaluate(tp.get("parameters", {}), context))
        log.extend(child.activities)
        if child.status == "Failed":
            raise RuntimeError(f"child pipeline {name} failed")
        return {"pipelineName": name}

    def _do_Fail(self, tp, activity, context, log, inside):
        raise RuntimeError(str(evaluate(tp.get("message", "failed"), context)))

    def _do_Wait(self, tp, activity, context, log, inside):
        return None


# ---------------------------------------------------------------------------- course data

CONTROL_TABLES = """
CREATE TABLE ctl_watermark (table_name VARCHAR, watermark TIMESTAMP);
INSERT INTO ctl_watermark VALUES ('orders', '1900-01-01');
CREATE TABLE ctl_tables (table_name VARCHAR, load_type VARCHAR, key_column VARCHAR, enabled BOOLEAN);
INSERT INTO ctl_tables VALUES
  ('customers', 'full', 'customer_id', true),
  ('products',  'full', 'product_id',  true),
  ('orders',    'incremental', 'order_id', true),
  ('payments',  'full', 'payment_id',  false);
CREATE TABLE etl_log (pipeline VARCHAR, activity VARCHAR, message VARCHAR);
CREATE TABLE dw_orders_history AS SELECT * FROM orders LIMIT 0;
"""


def course_database() -> duckdb.DuckDBPyConnection:
    """The course dataset (module 01) plus the control tables the pipelines use."""
    con = duckdb.connect()
    con.execute((REPO_ROOT / "modules/01_sql_for_data_engineering/data/retail.sql").read_text())
    con.execute(CONTROL_TABLES)
    return con


def load(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python -m de_course.adf pipeline.json [name=value ...]")
        return 2
    paths = Path(sys.argv[1]).resolve()
    children = {d["name"]: d for p in paths.parent.glob("*.json") if "properties" in (d := load(p))}
    parameters = dict(a.split("=", 1) for a in sys.argv[2:])
    run = Runner(course_database(), pipelines=children).run(load(paths), parameters)
    for a in run.activities:
        print(f"{a.status:<10} {a.name}  {a.error or a.output or ''}")
    print("pipeline:", run.status)
    return 0 if run.status == "Succeeded" else 1


if __name__ == "__main__":
    sys.exit(main())
