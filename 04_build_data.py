"""Builds cleaned per-order table (data/orders_clean.parquet) + prints data-quality counts and hour-band economics."""
import duckdb, os
os.makedirs('data', exist_ok=True)
c = duckdb.connect()
for s in duckdb.extract_statements(open('01_clean.sql').read()): c.execute(s)
q = lambda s: c.execute(s).df()

print("== DATA QUALITY (raw rows affected -> fix) ==")
print(q("""select
 (select count(*) from raw) raw_rows,
 (select count(*) from raw where city not in ('Bengaluru','Mumbai','Gurugram','Hyderabad')) city_spelling_rows,
 (select count(distinct city) from raw) raw_city_variants,
 (select count(*) from raw where created_at like '%Z') utc_rows,
 (select count(*) from raw where is_test) test_rows_raw,
 (select count(*) from raw where status='REFUNDED') refund_rows_raw,
 (select count(*) from raw where status='CANCELLED') cancelled_rows_raw,
 (select count(*) from raw) - (select count(*) from dedup) duplicates_removed,
 (select count(*) from (select * from raw group by all having count(*)>1)) exact_dup_groups,
 (select count(*) from dedup where is_test) test_after_dedup,
 (select count(*) from orders) clean_delivered""").T.to_string())

# Order-level table with costs. Store night cost is spread over each night-enabled store's night orders (matches Q6 totals).
c.execute("""CREATE TABLE oc AS
WITH base AS (
 SELECT o.*, s.night_enabled, r.rider_cost_per_order rc, hour(created_ist) hr,
  0.22*(gmv-discount)+delivery_fee-r.rider_cost_per_order-7 AS cm_var
 FROM orders o JOIN read_csv('stores.csv') s USING(store_id) JOIN read_csv('cost_rider_by_hour.csv') r ON r.hour=hour(o.created_ist)
 WHERE since_launch),
n AS (SELECT store_id, count(*) k FROM base WHERE daypart='night' GROUP BY 1),
nights AS (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE)+1 d FROM base)
SELECT b.order_id,b.customer_id,b.city,b.store_id,b.created_ist,
 date_diff('day',TIMESTAMP '2026-09-28',b.created_ist)//7+1 AS week, b.hr AS hour,
 CASE WHEN hr<4 THEN '00-04 night' WHEN hr<8 THEN '04-08' WHEN hr<12 THEN '08-12' WHEN hr<16 THEN '12-16' WHEN hr<20 THEN '16-20' ELSE '20-24' END AS hour_band,
 b.daypart, b.gmv, b.discount, b.delivery_fee, b.refund,
 (b.delivered_minutes<=b.promised_minutes)::INT AS on_time,
 b.cm_var, CASE WHEN b.daypart='night' THEN 2300.0*(SELECT d FROM nights)/n.k ELSE 0 END AS store_cost_alloc,
 coalesce(e.experiment_group,'none') AS exp_group
FROM base b LEFT JOIN n USING(store_id) LEFT JOIN read_csv('experiment_assignment.csv') e USING(customer_id)""")
c.execute("ALTER TABLE oc ADD COLUMN cm DOUBLE"); c.execute("UPDATE oc SET cm = cm_var - store_cost_alloc")
c.execute("COPY oc TO 'data/orders_clean.parquet' (FORMAT PARQUET)")
print("\n== CHECK: night CM/order (must be -21.52) ==")
print(q("select daypart, round(sum(cm)/count(*),2) cm from oc group by 1 order by 1"))
print("\n== HOUR BAND ECONOMICS ==")
print(q("""select hour_band, count(*) orders, round(avg(gmv),1) aov, round(avg(0.22*(gmv-discount)),1) goods_margin, round(avg(delivery_fee),1) fee,
 round(avg(cm_var-0.22*(gmv-discount)-delivery_fee),1) rider_pack_cost, round(avg(store_cost_alloc),1) store_cost, round(avg(cm),1) cm_per_order from oc group by 1 order by 1""").to_string(index=False))
print(q("""select city, hour_band, count(*) orders, round(avg(cm),1) cm_per_order from oc where daypart='night' or hour_band in ('12-16') group by all order by city, hour_band""").to_string(index=False))
print(q("select round(avg(cm_var),2) night_cm_before_store, round(avg(store_cost_alloc),2) store_per_order from oc where daypart='night'"))
print("break-even: night orders per store-night needed to cover 2300:")
print(q("""select round(avg(cm_var),1) var_margin_per_order, round(2300/avg(cm_var),1) breakeven_orders_per_store_night,
 round((select count(*) from oc where daypart='night')/(16.0*56),1) actual_orders_per_store_night from oc where daypart='night'"""))
print(q("select round(100*avg((refund>0)::int),2) pct_orders_refunded_night from oc where daypart='night'"))
