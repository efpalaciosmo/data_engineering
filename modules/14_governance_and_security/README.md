# Module 14 · Governance and security on Azure, Databricks and Fabric

> **Goal:** design access the way a security review expects: identities, least privilege, secrets,
> network isolation, fine-grained data access (row filters, column masks, ABAC), PII handling,
> lineage and audit. This is 15–20% of DP-750 and a large part of DP-700's first domain.

**Time:** ~10 h · **Runs on:** Free Edition / Fabric trial (SQL exercises), Azure notes.

## 1. Theory

### 1.1 Identity
- **Microsoft Entra ID** users and groups → synced to Databricks with SCIM / automatic identity
  management; Fabric uses Entra natively.
- **Service principals** for automation (CI/CD, jobs in prod). **Managed identities** for Azure
  resources (Access Connector for Databricks → storage; Fabric workspace identity → trusted access).
  Prefer **workload identity federation** (OIDC) over secrets for GitHub Actions.
- Grant to **groups**, not individuals. Separate admin, engineer, analyst and service roles.

### 1.2 Unity Catalog permissions
Privileges are hierarchical and inherited: `USE CATALOG` → `USE SCHEMA` → `SELECT/MODIFY` on tables.
Ownership, `MANAGE`, `BROWSE`, `EXTERNAL USE SCHEMA`; storage credentials and external locations
for paths; `CREATE`, `EXECUTE` on functions; volumes `READ/WRITE VOLUME`.
```sql
GRANT USE CATALOG ON CATALOG prod TO `data_analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.gold TO `data_analysts`;
SHOW GRANTS ON SCHEMA prod.gold;
```
**Workspace bindings** restrict which workspaces can see a catalog (e.g., prod catalog only in prod workspace).

### 1.3 Fine-grained access
- **Row filters and column masks:** SQL UDFs attached to a table:
  `ALTER TABLE t SET ROW FILTER f ON (region)`, `ALTER TABLE t ALTER COLUMN email SET MASK mask_email`.
- **ABAC (attribute-based access control):** governed **tags** on columns/tables (e.g. `pii=email`)
  plus **policies** at catalog/schema level that apply filters and masks to everything tagged, so new
  tables are protected automatically. Scales better than per-table filters.
- **Dynamic views** (legacy pattern): `CASE WHEN is_account_group_member('pii_readers') THEN email ELSE '***' END`.
- Fabric: OneLake security roles (folders/tables, RLS/CLS), Warehouse RLS/CLS/OLS/DDM (module 11).

### 1.4 Secrets and network
- Databricks **secret scopes** (Key Vault-backed on Azure): `dbutils.secrets.get(scope, key)`; values
  are redacted in notebook output. Unity Catalog **connections** for external databases.
- Network: VNet injection, no public IP (secure cluster connectivity), Private Link for front-end and
  back-end, storage firewall + private endpoints, Fabric managed private endpoints and private links,
  trusted workspace access, outbound access protection.

### 1.5 Privacy and compliance
Classify data (PII, sensitive), minimize what you keep, pseudonymize (salted hash / tokenization) in
silver, restrict raw PII to few people, and design **erasure** (GDPR/Habeas Data in Colombia, Ley 1581
de 2012): delete rows by key across layers, then `VACUUM` so old files with the data are removed;
remember time travel and backups. Sensitivity labels in Fabric/Purview travel with the data into Power BI and exports.

### 1.6 Lineage, audit, discovery
UC captures table and column **lineage** automatically (Catalog Explorer, `system.access.table_lineage`);
**audit logs** (`system.access.audit`, Azure diagnostic logs); data discovery with tags, comments,
certifications; **Delta Sharing** to share live tables with other organizations (open protocol) or
other Databricks workspaces, and Fabric external data sharing.

## 2. Exercises (`exercises.sql`, run on Databricks; solutions in `solutions/14_governance_and_security`)
1. Groups and grants for a 3-layer catalog: engineers write bronze/silver, analysts read gold only.
2. A row filter so `sales_co` sees only `country = 'CO'` rows and admins see everything.
3. A column mask on `email` that shows the domain only to non-PII readers.
4. Governed tag `pii` + an ABAC policy masking every column tagged `pii=email` in a schema.
5. Pseudonymize `document_number` with a salted SHA-256 using a secret from a secret scope.
6. A "right to be forgotten" procedure: delete a customer from bronze/silver/gold and make it permanent.
7. Query lineage and audit system tables to answer "who read `gold.customers` last week?"

## 3. Resources
- [Unity Catalog privileges](https://learn.microsoft.com/azure/databricks/data-governance/unity-catalog/manage-privileges/privileges) · [Row filters and column masks](https://learn.microsoft.com/azure/databricks/data-governance/unity-catalog/filters-and-masks/) · [ABAC](https://learn.microsoft.com/azure/databricks/data-governance/unity-catalog/abac/)
- [Secret management](https://learn.microsoft.com/azure/databricks/security/secrets/) · [Security best practices](https://learn.microsoft.com/azure/databricks/lakehouse-architecture/security-compliance-and-privacy/best-practices)
- [Fabric security overview](https://learn.microsoft.com/fabric/security/security-overview) · [OneLake security](https://learn.microsoft.com/fabric/onelake/security/get-started-security)
- [GDPR and CCPA compliance with Delta Lake](https://learn.microsoft.com/azure/databricks/security/privacy/gdpr-delta)

## 4. Certification mapping
DP-750 "Secure and govern Unity Catalog objects" (15–20%). DP-700 "Implement and manage an analytics
solution" (security, governance). Databricks Associate §7 (15%), Pro §6–7.
