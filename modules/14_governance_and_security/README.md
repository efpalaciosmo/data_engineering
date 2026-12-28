# Module 14 · Governance and security on Azure, Databricks and Fabric

> **Goal:** design access the way a security review expects: identities, least privilege, secrets,
> network isolation, fine-grained data access (row filters, column masks, ABAC), PII handling,
> lineage and audit. This is 15–20% of DP-750 and a large part of DP-700's first domain.

**Time:** ~10 h · **Runs on:** Free Edition / Fabric trial (SQL exercises), Azure notes.

## 1. Lessons
| Lesson | Topic | Time |
|---|---|---|
| [1 · Identities and privileges](lessons/01_identity_and_privileges.md) | Unity Catalog grants, layers, storage access | 2 h |
| [2 · Fine-grained access](lessons/02_fine_grained_access.md) | row filters, column masks, ABAC | 2 h |
| [3 · Personal data](lessons/03_personal_data.md) | pseudonymisation, k-anonymity, erasure | 3 h |
| [4 · Secrets, network, audit](lessons/04_secrets_network_audit.md) | Key Vault, private access, system tables, lineage | 2 h |

**Graded exercises:** [`exercises/pii.py`](exercises/pii.py): masking, keyed tokens, k-anonymity,
erasure (`uv run pytest modules/14_governance_and_security`).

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
