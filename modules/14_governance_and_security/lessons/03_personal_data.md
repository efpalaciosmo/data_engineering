# Lesson 3 · Personal data: minimise, pseudonymise, mask and erase

<!-- delta -->

**Time:** 3 h · **You will be able to:** protect identifiers in a pipeline and honour a deletion request, including old table versions.

---

## 1. Why this matters

Names, identity numbers and bank accounts are personal data (in Colombia, Law 1581 of 2012; in the EU,
GDPR). The pipeline design decides how many copies exist and whether they can be deleted.

## 2. The idea

| Technique | Reversible | Use |
|---|---|---|
| minimisation | - | do not ingest what you do not need |
| masking | no | show part of a value |
| pseudonymisation (keyed hash, token) | with the key or vault | join and count without seeing the identity |
| anonymisation | no, not even by combining | publish data |
| encryption | with the key | protect at rest and in transit |

Pseudonymised data is **still personal data**.

The examples use invented people.

## 3. Step by step

### 3.1 Why a plain hash is not enough

```python run
import hashlib, hmac
document = "1020304050"
plain = hashlib.sha256(document.encode()).hexdigest()

# an attacker tries every number in a small range: identity numbers are a tiny space
found = next(str(n) for n in range(1020000000, 1021000000)
             if hashlib.sha256(str(n).encode()).hexdigest() == plain)
print("recovered:", found)

key = b"kept-in-a-secret-store"
print("keyed:", hmac.new(key, document.encode(), hashlib.sha256).hexdigest()[:16], "...")
```

<!-- result -->
```text
recovered: 1020304050
keyed: 2a101a4f02f3c6d4 ...
```
<!-- /result -->

Without the key the same search is useless. The key lives in Key Vault or a secret scope, not in the
code, and is different from the data's access rights.

### 3.2 Normalise before hashing
```python run
def token(value):
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:12]

print(token("1.020.304.050") == token("1020304050"))
digits = lambda v: "".join(c for c in v if c.isdigit())
print(token(digits("1.020.304.050")) == token(digits("1020304050")))
```

<!-- result -->
```text
False
True
```
<!-- /result -->

One person written two ways becomes two people unless you normalise first.

### 3.3 Combinations identify people

```python run
from pyspark.sql import functions as F
people = spark.createDataFrame([
    ("Bogota", 1990, "F"), ("Bogota", 1990, "F"), ("Bogota", 1985, "M"),
    ("Bogota", 1985, "M"), ("Leticia", 1951, "F")], "city string, birth_year int, sex string")
people.groupBy("city", "birth_year", "sex").count().where("count < 2").show()
```

<!-- result -->
```text
+-------+----------+---+-----+
|   city|birth_year|sex|count|
+-------+----------+---+-----+
|Leticia|      1951|  F|    1|
+-------+----------+---+-----+
```
<!-- /result -->

No name, yet the one woman born in 1951 in Leticia is identifiable. **k-anonymity** asks that every
combination appears at least *k* times; generalise (age bands, region) or suppress until it does.

### 3.4 Deleting is not enough

```python run
import tempfile
path = f"{tempfile.mkdtemp()}/customers"
spark.createDataFrame([(42, "Person A"), (43, "Person B")], "id int, name string") \
     .write.format("delta").save(path)
spark.sql(f"DELETE FROM delta.`{path}` WHERE id = 42")
print("current rows:", spark.read.format("delta").load(path).count())
print("version 0 rows:", spark.read.format("delta").option("versionAsOf", 0).load(path).count())
```

<!-- result -->
```text
current rows: 1
version 0 rows: 2
```
<!-- /result -->

The person is still there in history. To remove them physically:

```sql
DELETE FROM main.silver.customers WHERE id = 42;
REORG TABLE main.silver.customers APPLY (PURGE);   -- rewrites files that only marked rows as deleted
VACUUM main.silver.customers;                      -- after the retention period (7 days by default)
```
And then the other places: bronze files, streaming sources, change data feed, exports, feature tables,
backups. Design for it: keep identifying fields in **one** table keyed by a surrogate id, so erasure
touches one place. (Crypto-shredding, deleting a per-person key, is the alternative.)

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| unsalted, unkeyed hashes of identifiers | HMAC with a secret key |
| PII copied into every layer | pseudonymise on the way into silver |
| real data in development | synthetic or masked data |
| personal data in logs and error messages | log keys or counts |
| shortening `VACUUM` retention casually | it breaks running readers and time travel |

## 5. Recap
- Collect less, separate identifiers, hash with a key, restrict raw access.
- Erasure = delete, purge, vacuum, in every copy.

## 6. Check yourself
1. Is hashed data anonymous?
2. After `DELETE`, what two things keep the row on disk in a table with deletion vectors?

<details><summary>Answers</summary>

1. No: it can often be reversed or linked.
2. The current file (only marked), and older files kept for time travel.
</details>

## 7. Practice
[`exercises/pii.py`](../exercises/pii.py) (`uv run pytest modules/14_governance_and_security`), shaped
like the `secop` columns of [`docs/datasets.md`](../../../docs/datasets.md). Then run your functions on
the real download **on your machine only**, and delete it afterwards. Questions 5 and 6 of
[`exercises.sql`](../exercises.sql).
