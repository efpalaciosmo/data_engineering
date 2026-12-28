import pytest

from de_course.exercises import load

pytestmark = pytest.mark.spark
m = load("09_data_quality_and_testing", "quality.py")
RULES = {"valid_id": "id IS NOT NULL", "positive_amount": "amount > 0", "known_currency": "currency IN ('COP','USD')"}


@pytest.fixture
def orders(spark):
    return spark.createDataFrame(
        [(1, 10.0, "COP"), (None, 5.0, "USD"), (3, -1.0, "EUR"), (4, None, "USD"), (5, 2.0, "USD")],
        "id long, amount double, currency string",
    )


def test_check_expectations(orders):
    assert m.check_expectations(orders, RULES) == {"valid_id": 1, "positive_amount": 2, "known_currency": 1}


def test_split_valid_quarantine(orders):
    valid, quarantine = m.split_valid_quarantine(orders, RULES)
    assert valid.columns == orders.columns
    assert sorted(r.id for r in valid.collect()) == [1, 5]
    q = {r.id: r.failed_rules for r in quarantine.collect()}
    assert q == {None: ["valid_id"], 3: ["known_currency", "positive_amount"], 4: ["positive_amount"]}


def test_assert_schema(spark, orders):
    from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

    m.assert_schema(orders, StructType([StructField("id", LongType()), StructField("amount", DoubleType()),
                                         StructField("currency", StringType())]))
    expected = StructType([StructField("id", StringType()), StructField("amount", DoubleType()),
                           StructField("created_at", StringType())])
    with pytest.raises(m.SchemaMismatch) as e:
        m.assert_schema(orders, expected)
    assert str(e.value).splitlines() == ["missing: created_at", "unexpected: currency", "type: id expected string got bigint"]


def test_profile(orders):
    p = m.profile(orders)
    assert p["id"] == {"nulls": 1, "distinct": 4, "min": 1, "max": 5}
    assert p["currency"]["distinct"] == 3 and p["amount"]["min"] == -1.0
