# Module 18 · Interview problem bank

> **Goal:** solve the classic SQL and PySpark questions under time pressure, and explain your choices.

**Time:** spread over weeks 5 to 8, two or three questions per session.

## Lessons
| # | Lesson | Time | You'll be able to |
|---|---|---|---|
| 1 | [The patterns behind interview questions](lessons/01_patterns.md) | 2 h | recognise the pattern and handle the follow-ups |

## Exercises (13 questions, each in SQL and in PySpark)

| Level | Questions |
|---|---|
| **Easy** | second highest salary · departments without employees · earning more than the manager · duplicate ids |
| **Medium** | top 3 per department · cancellation rate · running balance · monthly active users · median |
| **Hard** | login streaks · next day retention · mutual friends · sessions |

The data is in [`data/interview.sql`](data/interview.sql). Write SQL in `exercises/<level>/` and PySpark
in [`exercises/pyspark_questions.py`](exercises/pyspark_questions.py).

```bash
uv run pytest modules/18_interview_problems -k h01                   # SQL
uv run pytest modules/18_interview_problems -k spark_login_streaks   # PySpark
```

Rules for practice: no AI, a timer, and say the grain, ties and NULLs out loud before typing.

For design questions see [module 03, lesson 4](../03_data_modeling/lessons/04_lakehouse_and_design_interview.md);
for theory questions see [interview prep](../../docs/interview-prep/).
