# How to study with this course

## The loop for every lesson
1. **Read the lesson** (modules 01, 02 and 04 have step-by-step study guides in `lessons/`; the other
   modules use their README). Run every example and change something: predict the output first.
2. **Check yourself:** answer the questions at the end of the lesson without looking, then open the answers.
3. **Exercises:** do the ones the lesson's *Practice* section lists, easy before medium before hard,
   until the tests pass. Stuck for 30 minutes? Hint in the exercise text, then the lesson, then the
   docs, then the solution. After reading a solution, close it and rewrite it from memory the next day.
4. **Platform:** run the same idea on Databricks Free Edition or Fabric (the module's labs). The
   local engines are for fast feedback; the platforms are what you are certified on.
5. **Interview drill:** answer that topic's questions in `docs/interview-prep/` out loud.
6. **Track:** tick the objective in `docs/certifications/*.md` and update `progress/PROGRESS.md`.

Quick commands: `make test-sql` (SQL module), `make test-fast` (everything Krishiv can run, seconds),
`make test-module M=04_pyspark_foundations`, `make docs` (re-run lesson examples after you edit one).

## Using AI without losing interview readiness
You said you want to use AI, but not too much. A rule set that works:
- **No AI** for: exercises on first attempt, SQL/PySpark you will be asked to write in interviews, exam practice.
- **AI allowed** for: explaining an error message after you read it yourself, reviewing your finished code
  ("what would a senior reviewer change?"), generating fake test data, summarizing a long doc you already skimmed.
- **Always** verify what AI tells you against docs or a test; it is often out of date on Databricks/Fabric names.
- Never paste company data, credentials or internal code into a public AI tool.
- Once a week, do 30 minutes of "blank page" practice: write a window-function query or a MERGE from memory.

## The 8-week plan (about 15 to 20 h a week)

Starts Monday 4 January 2027 and ends Sunday 28 February 2027. Three exams inside the 8 weeks,
the Databricks Professional after it. The plan goes deep on what the exams and your job use (SQL,
PySpark, Delta, Databricks, Fabric) and keeps the rest to what interviews ask.

| Week | Dates | Study | Build | Milestone |
|---|---|---|---|---|
| 1 | Jan 4 to 10 | 00 setup; **01 SQL** (9 lessons, 30 exercises); **02 Python** (5 lessons, 22 exercises) | Databricks Free Edition account | `make test-sql` all green |
| 2 | Jan 11 to 17 | 03 modeling; **04 PySpark** (5 lessons, 24 exercises); **05 Delta** | **Project 1** (batch medallion) | optional: free Databricks training on Wed Jan 13, 6 to 8 AM Bogotá ([events](events.md)) |
| 3 | Jan 18 to 24 | 06 ingestion; 09 quality and testing; **start the Fabric trial**; 11 Fabric labs 1 to 2 | **Project 2** (incremental, CDC, SCD2) | Fabric trial running |
| 4 | Jan 25 to 31 | 11 Fabric labs 3 to 5 (Warehouse T-SQL, pipelines, Eventstream and KQL); Fabric parts of 13 CI/CD and 14 governance | **Project 5** (Fabric end to end) | DP-700 practice assessment, first try |
| 5 | Feb 1 to 7 | DP-700 review: [dp-700.md](certifications/dp-700.md) objective by objective, weak spots only | finish project 5 | **DP-700 exam** (end of week) |
| 6 | Feb 8 to 14 | **10 Databricks platform** (Unity Catalog, Auto Loader, Lakeflow pipelines and Jobs); 07 streaming; 08 orchestration; 12 performance | **Project 3** (streaming) | |
| 7 | Feb 15 to 21 | 13 bundles and IaC; 14 Unity Catalog governance; Databricks Associate review | **Project 4** (Azure Databricks production lakehouse) | **Databricks Data Engineer Associate** (end of week) |
| 8 | Feb 22 to 28 | DP-750 review (Azure-specific parts: networking, Key Vault, Entra, monitoring); 16 AI on the lakehouse; skim 15 MMDS | finish project 4 | **DP-750 exam** (end of week) |
| after | March | Databricks Professional review; 15 MMDS in depth | **Project 6** capstone | **Databricks Data Engineer Professional** |

How to fit a week of about 18 hours: five weekday sessions of 2 hours (lessons and exercises) and
one weekend block of 8 hours (projects and platform labs).

Why this order:
- **SQL and Python first, fast:** you already know both; week 1 fills the gaps the exams and
  interviews probe (windows, joins at the right grain, idempotent loads).
- **DP-700 first:** you use Fabric at work this year, so it pays off immediately, and the 60-day Fabric
  trial fits weeks 3 to 5 with time left for project 5.
- **Databricks Associate then DP-750:** the Associate checks the platform fundamentals; DP-750 adds the
  Azure-specific parts on top of the same knowledge, so it comes right after.

If a week slips, move the exam, not the practice: book each exam when its practice assessment is at
80% or more. DP-750 is a new exam (skills measured as of 14 January 2027); check its Learn page for
availability before booking. The Professional is a stretch goal after the 8 weeks.
