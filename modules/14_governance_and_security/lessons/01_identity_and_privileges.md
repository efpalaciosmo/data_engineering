# Lesson 1 · Identities and privileges

**Time:** 2 h · **You will be able to:** design least-privilege access for a lakehouse and explain how a permission is resolved.

---

## 1. Why this matters

"How would you give analysts access to gold but not to raw data?" is a design question, an exam
domain and a weekly task.

## 2. The idea

**Who** (identity) may do **what** (privilege) on **which object** (securable).

| Identity | For |
|---|---|
| user | a person, through Microsoft Entra ID |
| group | where grants should go |
| service principal | automation: CI/CD, production jobs |
| managed identity | an Azure resource acting by itself, no secret |

Unity Catalog objects form a hierarchy, and privileges **inherit downwards**:

```text
metastore ── catalog ── schema ── table / view / volume / function / model
                    storage credential ── external location
```

## 3. Step by step

### 3.1 The three keys to a table
```sql
GRANT USE CATALOG ON CATALOG prod          TO `data_analysts`;
GRANT USE SCHEMA  ON SCHEMA  prod.gold     TO `data_analysts`;
GRANT SELECT      ON SCHEMA  prod.gold     TO `data_analysts`;   -- every table, present and future
SHOW GRANTS ON SCHEMA prod.gold;
```
Without `USE CATALOG` and `USE SCHEMA`, `SELECT` gives nothing. There is no `DENY` in Unity Catalog:
do not grant what should not be had.

| Privilege | Allows |
|---|---|
| `SELECT`, `MODIFY` | read, write rows |
| `CREATE TABLE`, `CREATE SCHEMA` | create objects |
| `READ VOLUME`, `WRITE VOLUME` | files |
| `EXECUTE` | functions and models |
| `BROWSE` | see that an object exists and request access |
| `MANAGE` | manage permissions without owning |
| `ALL PRIVILEGES` | everything applicable: rarely what you want |

The **owner** can do anything with the object; make owners groups.

### 3.2 A layered model
| Group | bronze | silver | gold |
|---|---|---|---|
| ingestion service principal | read, write | | |
| transformation service principal | read | read, write | write |
| data engineers | read | read | read |
| analysts | | | read |

In production, people read and service principals write.

### 3.3 Access to storage
A **storage credential** (an Access Connector's managed identity) plus an **external location** (a
path) let Unity Catalog reach ADLS. Users get privileges on tables and volumes, not on the storage
account: direct storage roles would bypass the catalog.

**Workspace bindings** restrict a catalog to certain workspaces, so prod data is not reachable from
development even with a grant.

### 3.4 The same idea elsewhere
| Platform | Layers |
|---|---|
| Fabric | workspace roles → item permissions → OneLake and SQL security ([module 11](../../11_microsoft_fabric/lessons/05_security_and_governance.md)) |
| Azure | management roles (`Contributor`) are not data roles (`Storage Blob Data Reader`) |
| SQL Server | logins, users, roles, `GRANT`/`DENY` |

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| granting to individuals | groups |
| `ALL PRIVILEGES` to make an error go away | read which privilege is missing |
| engineers as admins everywhere | separate roles |
| storage account keys in notebooks | managed identity through Unity Catalog |
| personal tokens in production jobs | service principal |

## 5. Recap
- Grants flow down; three privileges are needed to read a table.
- Groups for people, service principals for jobs, managed identities for resources.

## 6. Check yourself
1. A user has `SELECT` on a table and still gets an error. What is probably missing?
2. Why should analysts have no role on the storage account?
3. How do you keep prod data out of the dev workspace?

<details><summary>Answers</summary>

1. `USE CATALOG` or `USE SCHEMA`.
2. It would let them read files and skip every table-level control.
3. Separate catalog bound to the prod workspace only.
</details>

## 7. Practice
Question 1 of [`exercises.sql`](../exercises.sql).
