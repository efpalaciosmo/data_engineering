-- e02_missing_values (easy) · lesson 1
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Every customer with a contact column: the email, or the text 'no email' when it is NULL,
-- and a city column: the city, or 'unknown' when it is NULL.
-- Output columns: customer_id, name, contact, city
-- ORDER BY: customer_id
SELECT customer_id, name,
       coalesce(email, 'no email') AS contact,
       coalesce(city, 'unknown')   AS city
FROM customers
ORDER BY customer_id;
