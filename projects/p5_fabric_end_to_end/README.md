# Project 5 · Microsoft Fabric end to end

**Level:** advanced · **After modules:** 11, 13, 14 · **Runs:** Fabric trial capacity or a sandbox workspace at work (no company data in a personal repo).

## Scenario
Your company standardizes on Fabric. Build a reference implementation the team can copy: batch +
real-time, Lakehouse + Warehouse, governed and deployed through dev/test/prod.

## Build
1. **Workspaces:** `p5-dev`, `p5-test`, `p5-prod` in a domain; workspace identity; roles per group.
2. **Ingestion:** shortcut to an ADLS Gen2 container (or OneLake sample data); metadata-driven pipeline
   (Lookup → ForEach → Copy) with a control table; a Copy job for an incremental SQL source; a Dataflow Gen2
   for a business-owned Excel/SharePoint list.
3. **Lakehouse medallion** with notebooks (PySpark, MERGE, SCD2), environment with pinned libraries,
   V-Order on gold, table maintenance scheduled.
4. **Warehouse gold** star schema with stored procedures, RLS/CLS/DDM, and a Direct Lake semantic model + report.
5. **Real-Time Intelligence:** Eventstream (sample data or project 3 producer via custom endpoint) →
   Eventhouse; KQL update policy and materialized view; Real-Time Dashboard; Activator alert.
6. **Lifecycle:** git integration on dev; deployment pipeline dev → test → prod with deployment rules and a
   variable library; **or** `fabric-cicd` from GitHub Actions (module 13). Document which you chose and why.
7. **Monitoring:** workspace monitoring + a KQL query pack for failures and slow runs; Capacity Metrics review.

## Acceptance criteria
- Promoting from dev to test changes connections automatically (no manual edits in test).
- A user in role `analyst_co` sees only Colombian rows in the report and the Warehouse.
- The pipeline is rerunnable for a given `run_date` without duplicates.
- A one-page "Fabric decisions" doc: Lakehouse vs Warehouse, pipeline vs Dataflow vs notebook,
  deployment pipelines vs fabric-cicd, with your reasoning. This maps directly to DP-700 case studies.
