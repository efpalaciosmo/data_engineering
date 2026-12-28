-- e09_emails_not_subscribed (easy) · lesson 4
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Customer emails that are NOT in newsletter_subscribers. Compare emails in lower case without
-- surrounding spaces, and output them that way. Ignore NULL emails. Careful: the subscribers table
-- has a NULL email.
-- Output columns: email
-- ORDER BY: email
SELECT lower(trim(email)) AS email FROM customers WHERE email IS NOT NULL
EXCEPT
SELECT lower(trim(email)) FROM newsletter_subscribers WHERE email IS NOT NULL
ORDER BY email;
