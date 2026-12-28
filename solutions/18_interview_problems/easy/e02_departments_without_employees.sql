-- e02_departments_without_employees (easy) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Departments that have no employees.
-- Output columns: dept_id, dept_name
-- ORDER BY: dept_id
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k e02
SELECT d.dept_id, d.dept_name FROM departments d
WHERE NOT EXISTS (SELECT 1 FROM employees e WHERE e.dept_id = d.dept_id)
ORDER BY d.dept_id;
