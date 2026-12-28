-- h03_mutual_friends (hard) · interview classic
-- Data: data/interview.sql (loaded for you by the test)
-- Task: For every pair of users who are friends, how many friends they have in common (include pairs with 0).
-- Output columns: user_a, user_b, mutual
-- ORDER BY: user_a, user_b
-- Write your query below, replacing the placeholder. Run: uv run pytest modules/18_interview_problems -k h03
WITH edges AS (
  SELECT user_a AS u, user_b AS f FROM friendships
  UNION ALL
  SELECT user_b, user_a FROM friendships
)
SELECT fr.user_a, fr.user_b, count(e2.f) AS mutual
FROM friendships fr
JOIN edges e1 ON e1.u = fr.user_a
LEFT JOIN edges e2 ON e2.u = fr.user_b AND e2.f = e1.f
GROUP BY fr.user_a, fr.user_b
ORDER BY fr.user_a, fr.user_b;
