-- m01_top3_salaries_per_department (medium) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: For each department, the employees whose salary is among its top 3 DISTINCT salaries (ties included).
-- Output columns: dept_name, emp_name, salary
-- ORDER BY: dept_name, salary DESC, emp_name
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k m01
WITH ranked AS (
  SELECT *, dense_rank() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS r FROM employees
)
SELECT d.dept_name, r.emp_name, r.salary
FROM ranked r JOIN departments d USING (dept_id)
WHERE r.r <= 3
ORDER BY d.dept_name, r.salary DESC, r.emp_name;
