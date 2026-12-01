-- Synthetic quality check; the repository analyzer never runs this SQL.
SELECT customer_id, COUNT(*) AS row_count
FROM demo_customers
GROUP BY customer_id
HAVING COUNT(*) > 1;
