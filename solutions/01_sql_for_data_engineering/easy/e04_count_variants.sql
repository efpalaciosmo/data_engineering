-- e04_count_variants (easy) · lesson 2
-- Data: data/retail.sql (same tables as the lessons)
-- Task: One row describing the customers table: how many customers, how many have an email,
-- how many have a city, and how many different countries there are.
-- Output columns: total_customers, with_email, with_city, distinct_countries
-- ORDER BY: (one row)
SELECT count(*) AS total_customers, count(email) AS with_email,
       count(city) AS with_city, count(DISTINCT country) AS distinct_countries
FROM customers;
