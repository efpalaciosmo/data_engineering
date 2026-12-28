-- m05_median_salary (medium) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: The median salary of each department, without using a median or percentile function.
-- Output columns: dept_id, median_salary
-- ORDER BY: dept_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k m05
WITH r AS (
  SELECT dept_id, salary,
         row_number() OVER (PARTITION BY dept_id ORDER BY salary, emp_id) AS rn,
         count(*) OVER (PARTITION BY dept_id) AS n
  FROM employees
)
SELECT dept_id, avg(salary) AS median_salary
FROM r
WHERE rn IN ((n + 1) // 2, (n + 2) // 2)
GROUP BY dept_id
ORDER BY dept_id;
