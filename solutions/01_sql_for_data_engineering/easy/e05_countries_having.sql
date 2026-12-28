-- e05_countries_having (easy) · lesson 2
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Countries that have at least 2 customers, with the number of customers.
-- Output columns: country, customers
-- ORDER BY: customers DESC, country
SELECT country, count(*) AS customers
FROM customers
GROUP BY country
HAVING count(*) >= 2
ORDER BY customers DESC, country;
