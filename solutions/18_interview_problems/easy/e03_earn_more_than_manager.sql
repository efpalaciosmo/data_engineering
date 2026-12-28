-- e03_earn_more_than_manager (easy) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: Employees who earn more than their manager.
-- Output columns: emp_name, salary, manager_salary
-- ORDER BY: emp_name
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k e03
SELECT e.emp_name, e.salary, m.salary AS manager_salary
FROM employees e JOIN employees m ON m.emp_id = e.manager_id
WHERE e.salary > m.salary
ORDER BY e.emp_name;
