# Lesson 5 · Security and governance

**Time:** 2 h · **You will be able to:** give the least access that does the job, at workspace, item, table, row and column level, and know which engine enforces each rule.

---

## 1. Why this matters

This is a third of DP-700's first domain, and the typical wrong design ("make everyone a
Contributor") is the one interviewers probe.

## 2. The idea

Access is checked in layers. Start at the narrowest layer that satisfies the need.

```text
workspace role   everything in the workspace
item permission  one item (shared with a person or group)
compute rules    SQL GRANT, RLS, CLS, masking      applies to that engine
OneLake security folders, tables, rows, columns    applies to the data, across engines
```

## 3. Step by step

### 3.1 Workspace roles

| Role | Can |
|---|---|
| Admin | everything, including managing access and deleting the workspace |
| Member | everything on items, share them, add members of lower roles |
| Contributor | create and edit items, read and write all data |
| Viewer | read items; data access can be restricted further |

Admin, Member and Contributor read and write **all** data in the workspace: row, column and
OneLake security rules do not restrict them. Consumers should be Viewers, or get only an item.
Give roles to Entra **groups**.

### 3.2 Item permissions

Sharing a lakehouse or warehouse grants **Read** (connect), optionally **ReadData** (read every
table through SQL), **ReadAll** (read the files in OneLake with Spark) and **Build** (make reports
on the semantic model).

### 3.3 Warehouse security in T-SQL

```sql
-- object and column level
GRANT SELECT ON dbo.dim_customer (customer_id, city, segment) TO [analysts@contoso.com];

-- dynamic data masking: the value is stored in clear and hidden in results
ALTER TABLE dbo.dim_customer ALTER COLUMN email ADD MASKED WITH (FUNCTION = 'email()');
ALTER TABLE dbo.dim_customer ALTER COLUMN phone ADD MASKED WITH (FUNCTION = 'partial(0,"XXX-",4)');
GRANT UNMASK ON dbo.dim_customer TO [pii_readers@contoso.com];
```

Row-level security is a predicate function plus a policy:

```sql
CREATE SCHEMA sec;
GO
CREATE FUNCTION sec.fn_city(@city AS varchar(50))
RETURNS TABLE WITH SCHEMABINDING AS
RETURN SELECT 1 AS ok
       FROM dbo.user_city
       WHERE city = @city AND user_name = USER_NAME();
GO
CREATE SECURITY POLICY sec.city_filter
    ADD FILTER PREDICATE sec.fn_city(city) ON dbo.dim_customer
    WITH (STATE = ON);
```

**Masking is not a security boundary.** A user who can write `WHERE salary > 100000` learns about a
masked value by filtering. For data they must not know, deny the column or filter the rows.

### 3.4 OneLake security

Roles defined on a lakehouse (or mirrored database): which folders and tables, optionally which
**rows** (a SQL predicate) and **columns**, and who is in the role. Because the rule lives with the
data, Spark, the SQL analytics endpoint (in user identity mode) and Power BI all apply it.

- Grant only: a role adds access, it does not subtract. Remove the person from broader roles,
  including the default reader role of the lakehouse.
- Admin, Member and Contributor bypass it.

### 3.5 Which rule protects which path

| Rule defined in | Protects | Does not protect |
|---|---|---|
| warehouse `GRANT`, RLS, DDM | T-SQL on the warehouse | direct file access by someone with OneLake rights |
| SQL analytics endpoint (delegated mode) | T-SQL on that endpoint | Spark |
| semantic model RLS | reports on that model | SQL and Spark |
| OneLake security | every engine that honours it | workspace Admins, Members, Contributors |

### 3.6 Governance

- **Sensitivity labels** (Microsoft Purview Information Protection) travel with exports.
- **Endorsement:** *Promoted* (anyone who can edit), *Certified* (approved reviewers), *Master data*.
- **Lineage view** shows upstream and downstream items; check it before changing a table.
- **Audit:** Fabric activities are in the Microsoft Purview audit log; **OneLake diagnostics**
  records data access into a lakehouse.
- **Domains** group workspaces by business area and delegate some settings to their admins.

### 3.7 Credentials

Use **workspace identity** or managed identity to reach storage, **trusted workspace access** and
**managed private endpoints** for firewalled sources, and Key Vault for secrets.

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| consumers as Contributors | they see and change everything | Viewer, or share one item |
| testing RLS as yourself (Admin) | it looks broken, or looks fine | test as a user without the role |
| masking used to hide salaries from analysts | inferred by filtering | column security |
| security only in the Power BI model | Spark and SQL bypass it | secure the data layer |

## 5. Recap

- Narrowest scope that works; groups, not people.
- High workspace roles bypass data rules.
- Know the enforcing engine of every rule.

## 6. Check yourself

1. Analysts may read two tables of a lakehouse with Spark, and no others. How?
2. A Contributor still sees all rows despite RLS. Bug?
3. Support staff should see only the last four digits of card numbers.

<details><summary>Answers</summary>

1. Make them Viewers (or share the item with Read only) and create a OneLake security role with
   those two tables; remove them from the default reader role.
2. No. Contributors bypass it. Change their role.
3. A `partial(0,"XXXX-",4)` mask, plus no `UNMASK`; if they must never recover it, do not store the
   full number where they can query it.
</details>

## 7. Practice

[Lab 03](../labs/lab03_warehouse_security.md) step 3, and
[module 14](../../14_governance_and_security/) for the same ideas in Unity Catalog.
