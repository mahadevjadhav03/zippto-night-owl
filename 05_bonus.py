"""Bonus 1: do night users also order more during the day?  Bonus 2: 4-week night demand forecast."""
import duckdb, numpy as np, pandas as pd
from scipy import stats
c = duckdb.connect()
for s in duckdb.extract_statements(open('01_clean.sql').read()): c.execute(s)

# ---------- Bonus 1 ----------
# Compare day orders per week BEFORE launch (weeks 1-8) and AFTER launch (weeks 9-16),
# for customers who ordered at night since launch vs customers who did not (difference-in-differences).
c.execute("""CREATE TABLE cu AS
SELECT customer_id,
  count(*) FILTER (NOT since_launch AND daypart='day')/8.0 AS day_pre,
  count(*) FILTER (since_launch AND daypart='day')/8.0 AS day_post,
  count(*) FILTER (since_launch AND daypart='night') AS night_n
FROM orders GROUP BY 1""")
d = c.execute("select * from cu where day_pre>0").df()          # customers active before launch
d['night_user'] = d.night_n > 0
d['chg'] = d.day_post - d.day_pre
a, b = d[d.night_user], d[~d.night_user]
print("BONUS 1: day orders per week, before vs after launch")
print(d.groupby('night_user')[['day_pre','day_post','chg']].mean().round(3), "\ncustomers:", d.night_user.value_counts().to_dict())
diff = a.chg.mean()-b.chg.mean(); se = np.sqrt(a.chg.var()/len(a)+b.chg.var()/len(b))
print(f"difference-in-differences = {diff:+.3f} day orders/week  95% CI [{diff-1.96*se:+.3f},{diff+1.96*se:+.3f}]  p={stats.ttest_ind(a.chg,b.chg,equal_var=False).pvalue:.4f}")
print(f"day orders per week before launch: night users {a.day_pre.mean():.3f}, non-night users {b.day_pre.mean():.3f}")

# ---------- Bonus 2 ----------
w = c.execute("""SELECT s.city, date_diff('day',TIMESTAMP '2026-09-28',created_ist)//7+1 AS wk, count(*) n
 FROM orders JOIN read_csv('stores.csv') s USING(store_id)
 WHERE since_launch AND daypart='night' GROUP BY 1,2 ORDER BY 1,2""").df()
p = w.pivot(index='wk', columns='city', values='n'); p['TOTAL'] = p.sum(axis=1)
print("\nBONUS 2: weekly night orders\n", p)
# Method: average of the last 4 weeks (weeks 5-8), because the launch bump faded by week 5. Backtest on week 8.
fc = p.loc[5:8].mean()
bt = p.loc[4:7].mean(); mape = (abs(bt - p.loc[8]) / p.loc[8]).mean()*100
lin = {col: np.polyval(np.polyfit(p.index, p[col], 1), [9,10,11,12]).mean() for col in p.columns}
lo, hi = p.loc[5:8].min(), p.loc[5:8].max()
out = pd.DataFrame({'forecast_per_week': fc.round(0), 'range_low': lo, 'range_high': hi, 'linear_trend_avg': pd.Series(lin).round(0)})
print("\n4-week forecast (weeks 9-12 after launch): orders per week\n", out)
print(f"4-week total (TOTAL): {fc['TOTAL']*4:,.0f}   backtest error predicting week 8 from weeks 4-7 (MAPE across cities): {mape:.1f}%")
nights = 56; per_order_cm = -21.52
print("Weekly night profit at forecast volume (about):", round(fc['TOTAL']*per_order_cm), "INR per week")
