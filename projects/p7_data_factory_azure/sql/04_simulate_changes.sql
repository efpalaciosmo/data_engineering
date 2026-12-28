-- A day of changes in the source system. Run it between two pipeline runs.
UPDATE src.customers SET city = N'Cartagena', updated_at = SYSUTCDATETIME() WHERE customer_id = 1;
UPDATE src.orders SET status = N'returned', updated_at = SYSUTCDATETIME() WHERE order_id = (SELECT MIN(order_id) FROM src.orders);
INSERT INTO src.products (product_id, name, category, unit_price, is_active)
SELECT MAX(product_id) + 1, N'Webcam', N'Electronics', 60.00, 1 FROM src.products;
