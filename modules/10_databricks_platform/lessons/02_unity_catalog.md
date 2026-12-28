# Lesson 2 · Unity Catalog: namespace, permissions and governance

**Time:** 2.5 h · **You will be able to:** design catalogs and schemas, grant the right privileges, mask and filter data, and explain managed against external tables.

---

## 1. Why this matters

Governance questions are a large part of DP-750 and the Professional exam, and every production
workspace depends on getting permissions right.

## 2. The idea

One catalog for all workspaces, with a three level name:

```text
catalog . schema . object          prod.sales.orders
                   (table, view, volume, function, model)
```

A common layout is one catalog per environment (`dev`, `test`, `prod`) and one schema per layer or
domain. The same code then runs everywhere, with the catalog as a parameter.

## 3. Step by step

### 3.1 Granting

Reading a table needs three privileges, one per level:

```sql
GRANT USE CATALOG ON CATALOG prod TO `analysts`;
GRANT USE SCHEMA ON SCHEMA prod.sales TO `analysts`;
GRANT SELECT ON TABLE prod.sales.orders TO `analysts`;
```

- Privileges are **inherited** downwards: `SELECT` on a schema covers its current and future tables.
- Grant to **groups**, not to people.
- Writing needs `MODIFY`; creating needs `CREATE TABLE` on the schema.
- Jobs in production run as a **service principal**, not as a person.

### 3.2 Managed against external

| | Managed table | External table |
|---|---|---|
| who decides the location | Unity Catalog | you (`LOCATION 'abfss://...'`) |
| `DROP TABLE` | removes metadata and data | removes metadata only |
| optimisation | auto compaction, predictive optimisation | manual |
| use it | by default | data shared with other engines, or being migrated |

External data is reached through a **storage credential** (an identity) and an **external location**
(a path allowed for that identity). Volumes follow the same managed and external split.

### 3.3 Row filters and column masks

```sql
CREATE FUNCTION prod.gov.mask_email(email STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('pii_readers') THEN email ELSE '***' END;

ALTER TABLE prod.sales.customers ALTER COLUMN email SET MASK prod.gov.mask_email;

CREATE FUNCTION prod.gov.own_country(country STRING) RETURNS BOOLEAN
RETURN is_account_group_member('admins') OR country = 'CO';

ALTER TABLE prod.sales.customers SET ROW FILTER prod.gov.own_country ON (country);
```

To apply rules across many tables, use **tags** with attribute-based access control (ABAC) policies.

### 3.4 Lineage, audit and discovery

Unity Catalog records table and column **lineage** automatically for work that runs through it. The
`system` catalog holds audit logs, billing usage, job runs and lineage as tables:

```sql
SELECT usage_date, sku_name, sum(usage_quantity) AS dbus
FROM system.billing.usage
GROUP BY ALL
ORDER BY usage_date DESC;
```

### 3.5 Sharing and federation

| Need | Feature |
|---|---|
| give another organisation read access without copying | Delta Sharing (the docs now call it OpenSharing) |
| query a database where it is | Lakehouse Federation (connections and foreign catalogs) |

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| only `SELECT` granted | permission error | add `USE CATALOG` and `USE SCHEMA` |
| grants to individuals | impossible to audit | groups from the identity provider |
| external tables by default | you maintain files and permissions twice | managed tables |
| personal data in bronze readable by all | compliance breach | restrict bronze, mask in silver |

## 5. Recap

- `catalog.schema.object`; privileges inherit downwards; usage privileges on every level.
- Managed by default.
- Masks and filters are SQL functions attached to tables; ABAC applies them by tag.
- System tables answer who read what and what it cost.

## 6. Check yourself

1. A user has `SELECT` on a table and gets "permission denied". Why?
2. What happens to the files when you drop a managed table, and an external one?
3. How do you let analysts see all rows but no email addresses?

<details><summary>Answers</summary>

1. Missing `USE CATALOG` or `USE SCHEMA` on the parents.
2. Managed: the data is deleted (after a retention window). External: the files stay.
3. A column mask on `email` that returns the value only for an allowed group, and `SELECT` for analysts.
</details>

## 7. Practice

`labs/lab01_unity_catalog.py`, `labs/lab05_system_tables.sql`.
