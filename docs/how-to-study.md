# How to study with this course

## The loop for every lesson
1. **Read the lesson** (modules 01 to 18 have study guides in `lessons/`). Run every example and
   change something: predict the output first.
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

## The 8-week plan (about 20 h a week)

Starts Monday 4 January 2027 and ends Sunday 28 February 2027, with three exams inside it.

**The whole course does not fit in these 8 weeks.** The module pages add up to roughly 210 hours,
before the projects, and 8 weeks at 15 to 20 hours give 120 to 160. So this is a **core path** of
about 160 hours (20 a week, the top of your range), and the rest comes in March and April.

| Week | Dates | Core study and build | Hours | Milestone |
|---|---|---|---|---|
| 1 | Jan 4 to 10 | 00 setup; **01 SQL** and **02 Python**, exercises first, lessons where you fail; Databricks Free Edition account | 17 | `make test-sql` green |
| 2 | Jan 11 to 17 | **04 PySpark**, **05 Delta** | 20 | optional: free Databricks training Wed Jan 13, 6 to 8 AM Bogotá ([events](events.md)) |
| 3 | Jan 18 to 24 | **17 Data Factory** and how-tos; **06 ingestion**; **03 modeling** lessons 1 to 3 | 21 | start the Fabric trial at the end of the week |
| 4 | Jan 25 to 31 | **11 Fabric** lessons 1 to 5 with their labs | 20 | DP-700 practice assessment, first try |
| 5 | Feb 1 to 7 | 11 lesson 6; 09 lessons 1 and 2; **[Data Factory on Azure](../projects/p7_data_factory_azure/README.md)** part 1; [DP-700](certifications/dp-700.md) review of weak objectives | 21 | **DP-700 exam** |
| 6 | Feb 8 to 14 | **10 Databricks platform** with labs; 08 orchestration; 18 interview problems | 21 | |
| 7 | Feb 15 to 21 | 07 streaming lessons 1 to 3; 13 lessons 1 and 2; Associate review | 20 | **Databricks Data Engineer Associate** |
| 8 | Feb 22 to 28 | 14 governance; 12 performance; 13 lesson 3; DP-750 review (networking, Key Vault, Entra, monitoring) | 22 | **DP-750 exam** |

| After | What |
|---|---|
| March | projects [1](../projects/p1_batch_medallion/README.md) to [3](../projects/p3_streaming_events/README.md), Data Factory parts 2 and 3; 03 lesson 4; 07 lesson 4; 09 lesson 3; 16 |
| April | projects [4](../projects/p4_azure_databricks_lakehouse/README.md) and [5](../projects/p5_fabric_end_to_end/README.md); Professional review; **Databricks Data Engineer Professional** |
| later | 15 MMDS in depth and [project 6](../projects/p6_capstone_entity_resolution/README.md) |

A week of 20 hours: five weekday sessions of 2 hours and one weekend block of 10.

The trade-off to decide before you start: three exams in 8 weeks leave almost no time for projects,
and projects are what you talk about in interviews. If interviews come first, move DP-750 to March and
put projects 1 and 4 into weeks 6 to 8.

Why this order:
- **SQL and Python first, fast:** you already know both; week 1 fills the gaps (windows, joins at the
  right grain, idempotent loads).
- **DP-700 first:** you use Fabric at work this year, so it pays off immediately, and the 60-day trial
  covers weeks 4 to 5 with time left for project 5.
- **Databricks Associate then DP-750:** the Associate checks the platform fundamentals; DP-750 adds the
  Azure-specific parts on top of the same knowledge.

If a week slips, move the exam, not the practice: book each exam when its practice assessment is at
80% or more. DP-750 is a new exam (skills measured as of 14 January 2027); check its Learn page for
availability before booking.
