-- Run from the folder that has the CSV files
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, types={'created_at':'VARCHAR'});

-- Fix time (legacy_pos is UTC, add 5:30) and city spellings
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city))
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'
    THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL '330 minutes'
    ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS created_ist
FROM raw;

-- One row per order_id (refund rows have their own id ending in -R)
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;

CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;

CREATE OR REPLACE TABLE orders AS
SELECT d.*, coalesce(r.refund,0) AS refund,
  created_ist >= TIMESTAMP '2026-09-28' AS since_launch,
  CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS daypart
FROM dedup d LEFT JOIN refunds r USING (order_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;
