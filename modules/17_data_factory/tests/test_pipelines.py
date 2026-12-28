"""Graded pipelines: each exercise is a JSON file that the local runner executes on the course data.

    uv run pytest modules/17_data_factory           # everything
    uv run pytest modules/17_data_factory -k m01    # one exercise
    uv run python -m de_course.adf modules/17_data_factory/exercises/easy/e01_copy_new_orders.json
"""

from de_course.adf import Runner, course_database, load
from de_course.exercises import path_for

MOD = "17_data_factory"


def pipeline(name):
    level = {"e": "easy", "m": "medium", "h": "hard"}[name[0]]
    return load(path_for(MOD, f"{level}/{name}.json"))


def runner(**pipelines):
    return Runner(course_database(), pipelines=pipelines)


def one(r, sql):
    return r.con.execute(sql).fetchone()[0]


def ok(run):
    assert run.status == "Succeeded", [(a.name, a.error) for a in run.activities if a.status == "Failed"]
    return run


def test_e01_copy_new_orders():
    r = runner()
    ok(r.run(pipeline("e01_copy_new_orders")))
    ok(r.run(pipeline("e01_copy_new_orders")))
    assert one(r, "SELECT count(*) FROM stg_orders") == 3
    ok(r.run(pipeline("e01_copy_new_orders"), {"since": "2024-04-01"}))
    assert one(r, "SELECT count(*) FROM stg_orders") == 7


def test_e02_copy_many_tables():
    r = runner()
    ok(r.run(pipeline("e02_copy_many_tables")))
    ok(r.run(pipeline("e02_copy_many_tables")))
    for table in ("customers", "products", "stores"):
        assert one(r, f"SELECT count(*) FROM stg_{table}") == one(r, f"SELECT count(*) FROM {table}")
    ok(r.run(pipeline("e02_copy_many_tables"), {"tables": ["orders"]}))
    assert one(r, "SELECT count(*) FROM stg_orders") == 18


def test_e03_skip_when_empty():
    r = runner()
    run = ok(r.run(pipeline("e03_skip_when_empty")))
    assert one(r, "SELECT count(*) FROM stg_orders") == 3
    assert one(r, "SELECT count(*) FROM etl_log") == 0

    r = runner()
    run = ok(r.run(pipeline("e03_skip_when_empty"), {"since": "2030-01-01"}))
    assert not [a for a in run.activities if a.name.startswith("Copy")]
    assert one(r, "SELECT message FROM etl_log") == "no new orders since 2030-01-01"


def test_m01_incremental_watermark():
    r = runner()
    ok(r.run(pipeline("m01_incremental_watermark")))
    assert one(r, "SELECT count(*) FROM dw_orders") == 18
    assert str(one(r, "SELECT watermark FROM ctl_watermark")) == "2024-05-20 11:11:00"
    ok(r.run(pipeline("m01_incremental_watermark")))
    assert one(r, "SELECT count(*) FROM dw_orders") == 18
    r.con.execute("INSERT INTO orders VALUES (200, 1, 1, '2024-06-01 10:00', 'completed')")
    run = ok(r.run(pipeline("m01_incremental_watermark")))
    assert [a.output["rowsCopied"] for a in run.activities if "rowsCopied" in a.output] == [1]
    assert one(r, "SELECT count(*) FROM dw_orders") == 19


def test_m02_metadata_driven():
    r = runner()
    ok(r.run(pipeline("m02_metadata_driven")))
    assert one(r, "SELECT count(*) FROM dw_orders") == 18
    assert one(r, "SELECT count(*) FROM information_schema.tables WHERE table_name = 'dw_payments'") == 0

    r.con.execute("UPDATE orders SET status = 'returned' WHERE order_id = 101")
    r.con.execute("DELETE FROM products WHERE product_id = 7")
    r.con.execute("INSERT INTO ctl_tables VALUES ('stores', 'full', 'store_id', true)")
    ok(r.run(pipeline("m02_metadata_driven")))
    assert one(r, "SELECT count(*) FROM dw_orders") == 18
    assert one(r, "SELECT status FROM dw_orders WHERE order_id = 101") == "returned"
    assert one(r, "SELECT count(*) FROM dw_products WHERE product_id = 7") == 0
    assert one(r, "SELECT count(*) FROM dw_stores") == 3


def test_m03_retry_and_alert():
    r = runner()
    r.faults["CopyCustomers"] = 2
    run = ok(r.run(pipeline("m03_retry_and_alert")))
    assert run.activity("CopyCustomers")[0].attempts == 3
    assert one(r, "SELECT count(*) FROM dw_customers") == 10
    assert one(r, "SELECT count(*) FROM etl_log") == 0

    r = runner()
    r.faults["CopyCustomers"] = 10
    assert r.run(pipeline("m03_retry_and_alert")).status == "Failed"
    assert "transient" in one(r, "SELECT message FROM etl_log")


def test_h01_parent_child():
    r = runner(h01_child=pipeline("h01_child"))
    run = ok(r.run(pipeline("h01_parent")))
    ok(r.run(pipeline("h01_parent")))
    assert run.variables["loaded"] == ["customers", "orders", "products"]
    assert one(r, "SELECT count(*) FROM dw_customers") == 10
    assert one(r, "SELECT count(*) FROM dw_orders") == 18


def test_h02_backfill_window():
    r = runner()
    months = ["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01", "2024-05-01", "2024-06-01"]
    windows = list(zip(months, months[1:]))
    for start, end in windows[::-1] + windows:
        ok(r.run(pipeline("h02_backfill_window"), {"windowStart": start, "windowEnd": end}))
    assert one(r, "SELECT count(*) FROM dw_orders_history") == 18
    assert one(r, "SELECT count(DISTINCT order_id) FROM dw_orders_history") == 18
