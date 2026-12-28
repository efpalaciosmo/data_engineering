# Lesson 2 · Row filters, column masks and attribute-based policies

**Time:** 2 h · **You will be able to:** hide rows and columns by group, and protect new tables automatically with tags.

---

## 1. Why this matters

Table grants are all or nothing. Real requirements are "each country sees its own rows" and "only HR
sees salaries".

## 2. The idea

A SQL function decides. A **row filter** returns true or false per row; a **column mask** returns the
value to show. Attach it to one table, or write a **policy** that applies it to everything carrying a
**tag**.

## 3. Step by step

### 3.1 On one table
```sql
CREATE FUNCTION main.sec.only_my_country(country STRING)
RETURN is_account_group_member('global_readers')
    OR (is_account_group_member('sales_co') AND country = 'CO');

ALTER TABLE main.gold.sales SET ROW FILTER main.sec.only_my_country ON (country);

CREATE FUNCTION main.sec.mask_account(number STRING)
RETURN CASE WHEN is_account_group_member('finance') THEN number
            ELSE concat('XXXXXX', right(number, 4)) END;

ALTER TABLE main.gold.suppliers ALTER COLUMN account_number SET MASK main.sec.mask_account;
```
Everyone queries the same table and sees their own version.

### 3.2 Attribute-based access control (ABAC)
```sql
CREATE GOVERNED TAG pii VALUES ('email', 'account');
ALTER TABLE main.gold.suppliers ALTER COLUMN account_number SET TAGS ('pii' = 'account');

CREATE FUNCTION main.sec.last4(v STRING) RETURN concat('XXXXXX', right(v, 4));

CREATE POLICY mask_accounts
ON CATALOG main
COLUMN MASK main.sec.last4
TO `account users` EXCEPT `finance`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'account') AS account_col
ON COLUMN account_col;

SHOW EFFECTIVE POLICIES ON TABLE main.gold.suppliers;
```

| | per-table filter or mask | ABAC policy |
|---|---|---|
| defined by | table owner | catalog or schema owner |
| new tables | must be configured | covered when tagged |
| table owner can remove it | yes | no |
| exemptions | inside the function | `EXCEPT` |

ABAC needs someone to **tag** columns correctly; governed tags restrict who may set which values.

### 3.3 Dynamic views, the older way
```sql
CREATE VIEW main.share.customers AS
SELECT customer_id,
       CASE WHEN is_account_group_member('pii_readers') THEN email ELSE '***' END AS email
FROM main.silver.customers;
```
Grant the view, not the table. Useful when consumers cannot use filters, but easy to bypass if the
base table is also granted.

### 3.4 In Fabric and SQL
OneLake security roles (row and column level for every engine); Warehouse row-level security, column
`GRANT`, and dynamic data masking. **Dynamic data masking is obfuscation**: a user who can write
predicates can infer masked values, so combine it with column permissions.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| a slow function (lookups per row) | keep it simple; group membership checks over subqueries |
| testing only as an admin | test with a member of each group |
| masking in gold while silver is open | restrict every copy |
| relying on the mask as the only control | least privilege first |

## 5. Recap
- Filters hide rows, masks hide values; policies plus tags scale them.
- Test as the restricted user.

## 6. Check yourself
1. A new table has an account column. What must happen for the policy to protect it?
2. Why is `WHERE account_number LIKE '12%'` a risk with masking in some engines?

<details><summary>Answers</summary>

1. The column must carry the tag (manually, or by classification).
2. The predicate may run on the real values, so results leak them.
</details>

## 7. Practice
Questions 2 to 4 of [`exercises.sql`](../exercises.sql).
