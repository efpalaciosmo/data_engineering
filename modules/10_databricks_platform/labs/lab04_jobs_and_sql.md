# Lab 04 · Lakeflow Jobs, Databricks SQL and Genie

1. **Job:** Jobs & Pipelines → Create → Job named `orders_daily`.
   - Task 1 `ingest`: *Pipeline* task → the lab 03 pipeline.
   - Task 2 `quality_gate`: *SQL* task on the serverless warehouse, query:
     `SELECT IF(count(*) = 0, raise_error('no orders today'), 'ok') FROM workspace.silver.orders_silver WHERE created_at >= current_date()`
     (depends on `ingest`).
   - Task 3 `notify_failure`: a notebook that prints the failing run, with **Run if** = *At least one failed*.
   - Add a job parameter `run_date` defaulting to `{{job.start_time.iso_date}}`, pass it to the notebook.
   - Add a schedule (daily 06:00 America/Bogota) and an email notification on failure.
   - Trigger a run, then break the SQL on purpose and use **Repair run** to rerun only the failed task.
2. **Task values:** in a notebook task `dbutils.jobs.taskValues.set(key="rows", value=n)`, read it in a
   downstream task with `{{tasks.<task_key>.values.rows}}`.
3. **SQL:** in the SQL editor, write the top-10 customers by revenue last 30 days; save it; add an
   **alert** when today's revenue < 50% of the 7-day average.
4. **Dashboard:** build an AI/BI dashboard with revenue per day and per currency.
5. **Genie:** create a Genie space over `gold.customer_revenue_gold` and `silver.orders_silver`.
   Add *instructions* ("revenue means sum(amount) in COP; convert USD at 4,000"), one example SQL
   query, and ask three questions. Note where Genie was wrong and what instruction fixed it.
6. **Export the job as YAML** (job page → ⋮ → *View as code*). Keep it: module 13 turns it into a
   Declarative Automation Bundle.

Questions to answer in your notes: job compute vs serverless jobs vs all-purpose for this job; what
"max concurrent runs" protects you from; how file-arrival and table-update triggers would change the design.
