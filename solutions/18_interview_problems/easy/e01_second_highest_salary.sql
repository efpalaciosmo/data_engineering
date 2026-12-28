-- e01_second_highest_salary (easy) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: The second highest DISTINCT salary in the company, as one row (NULL if there is none).
-- Output columns: salary
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k e01
SELECT max(salary) AS salary FROM employees WHERE salary < (SELECT max(salary) FROM employees);
