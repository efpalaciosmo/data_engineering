-- Module 14 exercises. Catalog `workspace` in Free Edition (groups may not be creatable there:
-- write the statements anyway). Tables used: silver.customers(customer_id, name, email,
-- document_number, country), gold.customers (same columns, aggregated features).

-- 1. Grants: group data_engineers can create/modify in bronze and silver; data_analysts can only read gold.

-- 2. Row filter on silver.customers: members of sales_co see country = 'CO'; admins see all.

-- 3. Column mask on silver.customers.email: pii_readers see the full email, others see '***@domain'.

-- 4. Governed tag + ABAC: tag email columns with pii=email and create a schema-level policy that masks them.

-- 5. Pseudonymize document_number in a new column doc_hash with a salted SHA-256 (salt from secret scope 'pii', key 'salt').

-- 6. Right to be forgotten for customer_id = 42 across bronze, silver, gold. Make it permanent.

-- 7. Who read gold.customers in the last 7 days?
