-- m08_email_domains (medium) · lesson 7
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Number of customers per email domain (the part after @, lower case). Skip NULL emails.
-- Output columns: domain, customers
-- ORDER BY: customers DESC, domain
SELECT split_part(lower(trim(email)), '@', 2) AS domain, count(*) AS customers
FROM customers
WHERE email IS NOT NULL
GROUP BY 1
ORDER BY customers DESC, domain;
