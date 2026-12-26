-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0*count(*) FILTER (daypart='night')/count(*),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4, Q5, Q9
SELECT daypart, count(*) AS n, round(avg(gmv),2) AS aov,
  round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct,
  round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY daypart;
-- Q6 and Q7 (ALL = overall). Store cost = 2300 x night stores x every night since launch
CREATE OR REPLACE TABLE margin AS
WITH c AS (SELECT * FROM read_csv('cost_rider_by_hour.csv')),
nights AS (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE)+1 AS n FROM orders),
o AS (
  SELECT s.city, daypart, count(*) AS orders,
    sum(0.22*(gmv-discount)+delivery_fee-rider_cost_per_order-7) AS cm, sum(refund) AS refunds
  FROM orders JOIN c ON c.hour=hour(created_ist)
  JOIN read_csv('stores.csv') s USING (store_id)
  WHERE since_launch GROUP BY ALL),
sc AS (
  SELECT city, 'night' AS daypart, count(*)*2300*(SELECT n FROM nights) AS store_cost
  FROM read_csv('stores.csv') WHERE night_enabled GROUP BY city)
SELECT o.*, coalesce(store_cost,0) AS store_cost FROM o LEFT JOIN sc USING (city, daypart);

SELECT coalesce(city,'ALL') AS city, daypart,
  round((sum(cm)-sum(store_cost))/sum(orders),2) AS cm_per_order,
  round((sum(cm)-sum(store_cost)-sum(refunds))/sum(orders),2) AS cm_if_refunds_deducted
FROM margin GROUP BY GROUPING SETS ((city,daypart),(daypart)) ORDER BY daypart, cm_per_order;
-- Q8
SELECT round(100.0*count(*) FILTER (n>=2)/count(*),2) AS night_repeat_pct, count(*) AS night_customers
FROM (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND daypart='night' GROUP BY 1);
-- Q10
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicates_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH n AS (SELECT customer_id, count(*) AS k FROM orders WHERE since_launch AND daypart='night' GROUP BY 1),
g AS (SELECT experiment_group AS grp, count(*) AS users, sum(coalesce(k,0))/count(*) AS per_user
  FROM read_csv('experiment_assignment.csv') LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT *, round(100*(per_user/max(per_user) FILTER (grp='control') OVER ()-1),2) AS lift_pct FROM g;
