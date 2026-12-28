# Lesson 4 · Secrets, networks, audit and lineage

**Time:** 2 h · **You will be able to:** keep credentials and traffic private, and answer "who read this table?".

---

## 1. Why this matters

A security review asks where the passwords are, which networks can reach the data, and how you would
know if someone misused it.

## 2. The idea

Defence in layers: identity (who), network (from where), data controls (what), logs (what happened).

## 3. Step by step

### 3.1 Secrets
```python
password = dbutils.secrets.get(scope="kv-data", key="erp-password")   # printed as [REDACTED]
```
A **secret scope** backed by Azure Key Vault. Redaction is a courtesy, not a protection: anyone who can
run code with access to the scope can use the value. Better than any secret: **managed identity**, or
a Unity Catalog **connection** or **service credential** that users use without seeing it.

### 3.2 Network
| Need | Azure Databricks | Fabric |
|---|---|---|
| compute without public IPs | secure cluster connectivity | managed |
| your own network | VNet injection | managed virtual networks |
| reach private sources | private endpoints, serverless network connectivity config | managed private endpoints, gateways |
| users reach the service privately | front-end Private Link | private links |
| storage closed to the internet | storage firewall + private endpoint | trusted workspace access |
| stop data leaving | egress controls | outbound access protection |

### 3.3 Audit: who did what
```sql
SELECT event_time, user_identity.email AS who, action_name, request_params
FROM system.access.audit
WHERE service_name = 'unityCatalog'
  AND action_name = 'getTable'
  AND request_params.full_name_arg = 'main.gold.customers'
  AND event_date >= current_date() - INTERVAL 7 DAYS
ORDER BY event_time DESC;
```

### 3.4 Lineage: what came from where
```sql
SELECT DISTINCT target_table_full_name, entity_type, created_by
FROM system.access.table_lineage
WHERE source_table_full_name = 'main.silver.customers'
  AND event_date >= current_date() - INTERVAL 30 DAYS;
```
Use it for impact analysis before changing a column, and to find every copy of personal data.
Catalog Explorer draws the same graph, down to columns.

### 3.5 Discovery and sharing
Comments, tags and certification help people find the right table. **Delta Sharing** shares live
tables with other organisations without copying. In Azure and Fabric, **Microsoft Purview** provides
the catalogue, sensitivity labels and audit.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| a secret in code, a widget default or a job parameter | secret scope or managed identity |
| firewall "allow all" to make a test pass, then forgotten | private endpoints; review rules |
| enabling logs after the incident | enable and retain them from the start |
| one shared service principal for everything | one per application and environment |

## 5. Recap
- Prefer identities without secrets; close networks; keep logs; use lineage for impact.

## 6. Check yourself
1. Does secret redaction stop a user from exfiltrating a secret?
2. Which system table tells you which dashboards read a table?

<details><summary>Answers</summary>

1. No. Restrict who can read the scope.
2. `system.access.table_lineage`.
</details>

## 7. Practice
Question 7 of [`exercises.sql`](../exercises.sql). Then list every identity and secret used by
[project 7](../../../projects/p7_data_factory_azure/README.md): how many secrets are there?
