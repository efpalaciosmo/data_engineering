import hashlib
import hmac

import pytest

from de_course.exercises import load

pytestmark = pytest.mark.spark
m = load("14_governance_and_security", "pii.py")
DOC = "n_mero_de_documento_supervisor"


def test_mask_accounts(spark):
    df = spark.createDataFrame(
        [(1, "0011223344"), (2, "1234"), (3, "No definido"), (4, None), (5, "")], "id int, n_mero_de_cuenta string")
    out = {r.id: r.n_mero_de_cuenta for r in m.mask_accounts(df).collect()}
    assert out == {1: "XXXXXX3344", 2: "XXXXXX", 3: None, 4: None, 5: None}


def test_pseudonymize(spark):
    df = spark.createDataFrame(
        [(1, "1.020.304-5"), (2, "10203045"), (3, "No definido"), (4, None)], f"id int, {DOC} string")
    out = m.pseudonymize(df, DOC, "test-key")
    assert out.columns == ["id", f"{DOC}_token"]
    got = {r.id: r[f"{DOC}_token"] for r in out.collect()}
    expected = hmac.new(b"test-key", b"10203045", hashlib.sha256).hexdigest()
    assert got == {1: expected, 2: expected, 3: None, 4: None}
    other = {r.id: r[f"{DOC}_token"] for r in m.pseudonymize(df, DOC, "another-key").collect()}
    assert other[1] != expected


def test_rare_groups(spark):
    df = spark.createDataFrame(
        [("Bogota", "A"), ("Bogota", "A"), ("Leticia", "B")], "city string, role string")
    assert [tuple(r) for r in m.rare_groups(df, ["city", "role"], 2).collect()] == [("Leticia", "B", 1)]
    assert m.rare_groups(df, ["city", "role"], 1).count() == 0


def test_erase_person(spark):
    tables = {
        "contracts": spark.createDataFrame([("c1", "77"), ("c2", "88"), ("c3", None)], "contract string, doc string"),
        "payments": spark.createDataFrame([("p1", "77"), ("p2", "77")], "payment string, doc string"),
        "cities": spark.createDataFrame([("Cali",)], "city string"),
    }
    out, removed = m.erase_person(tables, "doc", "77")
    assert removed == {"contracts": 1, "payments": 2, "cities": 0}
    assert sorted(r.contract for r in out["contracts"].collect()) == ["c2", "c3"]
    assert out["payments"].count() == 0 and out["cities"].count() == 1
