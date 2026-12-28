# Module 00 · Orientation: the data engineering landscape

> **Goal:** a map before the journey. What data engineers do, how the Azure data platform fits
> together, and how this course takes you from "I know some Python, SQL and Azure" to production work
> and four certifications.

**Time:** ~3 h.

## 1. What a data engineer does
Build and run the systems that turn raw data into reliable, well-modeled, governed, cost-efficient
datasets for analytics, ML and applications. The lifecycle (from *Fundamentals of Data Engineering*):
**generation → ingestion → storage → transformation → serving**, with the undercurrents **security,
data management, DataOps, architecture, orchestration, software engineering**. Every module in this
course maps to one of those.

## 2. The platforms you will use
```
                  ┌──────────────── Microsoft Entra ID (identity) ────────────────┐
 Sources          │                                                                │
 (SQL DBs, SaaS,  │  Azure Databricks                     Microsoft Fabric          │
  files, events)──┼─▶ Lakeflow Connect / Auto Loader      Pipelines / Dataflow Gen2  │
                  │   Spark, Lakeflow pipelines, Jobs     Spark notebooks, Warehouse │
 Event Hubs ──────┼─▶ Structured Streaming                Eventstream → Eventhouse   │
                  │   Unity Catalog (governance)          OneLake, Purview, domains  │
                  │           │        Delta Lake on ADLS Gen2 / OneLake  │           │
                  │           └─────── shortcuts, mirroring, Delta Sharing ┘         │
                  └──────────▶ Power BI (Direct Lake), Databricks SQL, Genie, apps ──┘
```
- **Databricks** is the code-first engineering platform (also on Azure as Azure Databricks).
- **Fabric** is Microsoft's SaaS analytics suite; you will use it at work this year.
- Both store tables as **Delta Lake**, which is why module 05 is the backbone of everything.

## 3. How to study (see docs/how-to-study.md for the full method)
1. Read a module's theory (≈ 20–30% of the time). Follow the links: the Microsoft Learn units are the
   official exam material; MMDS chapters give you the "why".
2. Do the exercises **before** looking at solutions; make the tests go green (`make test-module M=...`).
3. Do the matching project milestone. Projects are what you show in interviews.
4. Answer the interview questions for that module out loud, then check the answers.
5. Tick the objectives in `docs/certifications/*.md` and update `progress/PROGRESS.md`.

## 4. Setup checklist
- [ ] Local environment working: `make setup`, then `make box CMD="make test-solutions"` (docs/setup.md)
- [ ] Databricks Free Edition account (free, no card)
- [ ] Fabric: a sandbox workspace at work, or a 60-day trial (start it when you reach module 11, not before)
- [ ] Azure subscription with a **budget alert** before creating any paid resource
- [ ] GitHub repo cloned, a `progress` branch or your own notes folder

## 5. Self-check
- Explain batch vs streaming, OLTP vs OLAP, data lake vs warehouse vs lakehouse in one sentence each.
- Name the medallion layers and what each guarantees.
- Which of Databricks/Fabric would you choose for: a SQL-only BI team? a team of Python engineers with
  heavy ML? an org already on Power BI and Microsoft 365? (There is no single right answer: argue it.)
