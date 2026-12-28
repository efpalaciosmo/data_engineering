# How to study with this course

## The loop for every module (≈ 1 week at 8–10 h/week)
1. **Theory (20–30%)** – read the module README, then the linked Microsoft Learn units (official exam
   content) and the MMDS chapter when there is one. Write 5–10 lines of your own notes.
2. **Exercises (40%)** – solve `exercises/` until `make test-module M=<module>` is green.
   Attempt first. Stuck for 30 minutes? Read the hint in the docstring, then the docs, then the solution.
   After reading a solution, close it and write it again from memory the next day.
3. **Project milestone (20–30%)** – apply the module in its project. This is what turns knowledge into experience.
4. **Interview drill (10%)** – answer that module's questions in `docs/interview-prep/` out loud, then compare.
5. **Track** – tick objectives in `docs/certifications/*.md`, update `progress/PROGRESS.md`.

## Using AI without losing interview readiness
You said you want to use AI, but not too much. A rule set that works:
- **No AI** for: exercises on first attempt, SQL/PySpark you will be asked to write in interviews, exam practice.
- **AI allowed** for: explaining an error message after you read it yourself, reviewing your finished code
  ("what would a senior reviewer change?"), generating fake test data, summarizing a long doc you already skimmed.
- **Always** verify what AI tells you against docs or a test; it is often out of date on Databricks/Fabric names.
- Never paste company data, credentials or internal code into a public AI tool.
- Once a week, do 30 minutes of "blank page" practice: write a window-function query or a MERGE from memory.

## Suggested 40-week plan (8–10 h/week)
| Weeks | Modules / projects | Milestone |
|---|---|---|
| 1 | 00 orientation, setup | local tests green, Free Edition account |
| 2–3 | 01 SQL, 02 Python | |
| 4 | 03 modeling | |
| 5–6 | 04 PySpark, 05 Delta | **Project 1** milestones 1–3 |
| 7–8 | 06 ingestion, 09 quality | Project 1 done |
| 9–13 | 11 Fabric (start trial wk 9), 13 CI/CD (Fabric part), 14 governance (Fabric part) | **Project 5** |
| 14 | DP-700 review + practice assessment | **DP-700 exam** (helps you at work this year) |
| 15–16 | 07 streaming, 08 orchestration | **Project 2** |
| 17–20 | 10 Databricks, 12 performance | Project 3 |
| 21–22 | Databricks Associate review | **Databricks Data Engineer Associate** |
| 23–26 | 13 bundles/IaC, 14 UC governance | Project 4 · **DP-750 exam** (~wk 26) |
| 27–32 | 15 MMDS, 16 AI | **Project 6** capstone |
| 33–40 | Professional review, interview prep, portfolio polish | **Databricks Data Engineer Professional** |

Why DP-700 first: you will use Fabric at work in the next year, so it pays off immediately and the
trial capacity fits a focused 6-week block. Adjust freely: the order of modules 07–16 is flexible.
