import duckdb, numpy as np, pandas as pd
from scipy import stats
c = duckdb.connect()
for f in ['01_clean.sql']:
    for s in duckdb.extract_statements(open(f).read()): c.execute(s)
c.execute("""CREATE TABLE u AS
SELECT e.customer_id, e.experiment_group g, cu.city, cu.signup_date,
 (SELECT count(*) FROM orders o WHERE o.customer_id=e.customer_id AND NOT since_launch) pre_orders,
 (SELECT count(*) FROM orders o WHERE o.customer_id=e.customer_id AND since_launch AND daypart='night') night_n,
 (SELECT count(*) FROM orders o WHERE o.customer_id=e.customer_id AND since_launch AND daypart='day') day_n
FROM read_csv('experiment_assignment.csv') e JOIN read_csv('customers.csv') cu USING (customer_id)""")
u = c.execute("select * from u").df()
f, k = u[u.g=='free_delivery'], u[u.g=='control']
print("1 RANDOMISATION CHECK")
print(u.g.value_counts().to_dict(), 'SRM p =', round(stats.chisquare(u.g.value_counts().values).pvalue,3))
print('city chi2 p =', round(stats.chi2_contingency(pd.crosstab(u.city,u.g))[1],3))
print('pre-launch orders/user  free %.3f ctrl %.3f  p=%.3f' % (f.pre_orders.mean(), k.pre_orders.mean(), stats.ttest_ind(f.pre_orders,k.pre_orders,equal_var=False).pvalue))
print('signup date mean diff days p=%.3f' % stats.ttest_ind(pd.to_datetime(f.signup_date).astype('int64'),pd.to_datetime(k.signup_date).astype('int64'),equal_var=False).pvalue)

def diff_ci(a,b,name):
    d=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    p=stats.ttest_ind(a,b,equal_var=False).pvalue
    print(f"{name:28s} free {a.mean():.4f} ctrl {b.mean():.4f} diff {d:+.4f} [{d-1.96*se:+.4f},{d+1.96*se:+.4f}] lift {100*d/b.mean():+.1f}%  p={p:.4g}")
print("\n2 EFFECT ON NIGHT BEHAVIOUR (per assigned user, since launch)")
diff_ci(f.night_n,k.night_n,'night orders per user')
diff_ci((f.night_n>0).astype(float),(k.night_n>0).astype(float),'night conversion (>=1 order)')
diff_ci(f.night_n[f.night_n>0],k.night_n[k.night_n>0],'freq among night buyers')
diff_ci(f.day_n,k.day_n,'day orders per user (cannib.)')
# bootstrap CI on lift
rng=np.random.default_rng(1); a,b=f.night_n.values,k.night_n.values
bs=[a[rng.integers(0,len(a),len(a))].mean()/b[rng.integers(0,len(b),len(b))].mean()-1 for _ in range(3000)]
print('bootstrap 95%% CI for lift: [%.1f%%, %.1f%%]' % tuple(100*np.percentile(bs,[2.5,97.5])))

o = c.execute("""SELECT o.*, e.experiment_group g, s.night_enabled, r.rider_cost_per_order rc
 FROM orders o JOIN read_csv('experiment_assignment.csv') e USING (customer_id)
 JOIN read_csv('stores.csv') s USING (store_id) JOIN read_csv('cost_rider_by_hour.csv') r ON r.hour=hour(o.created_ist)
 WHERE since_launch AND daypart='night'""").df()
o['cm']=0.22*(o.gmv-o.discount)+o.delivery_fee-o.rc-7
print("\n3 NIGHT ORDER ECONOMICS BY GROUP (before fixed store cost)")
print(o.groupby('g').agg(orders=('gmv','size'),aov=('gmv','mean'),fee=('delivery_fee','mean'),disc=('discount','mean'),cm_per_order=('cm','mean')).round(2))
diff_ci(o[o.g=='free_delivery'].gmv,o[o.g=='control'].gmv,'AOV')
nights=56; fixed=4*4*2300*nights
for g,n in [('free_delivery',len(f)),('control',len(k))]:
    d=o[o.g==g]; share=len(d)/len(o)
    tot=d.cm.sum()-fixed*share
    print(f"{g}: total night profit after store cost share = INR {tot:,.0f}; per assigned user = {tot/n:.2f}")

print("\n4 NOVELTY: weekly night orders per user")
o['week']=((o.created_ist-pd.Timestamp('2026-09-28')).dt.days//7)+1
w=o.groupby(['week','g']).size().unstack()
w['free/user']=w.free_delivery/len(f); w['ctrl/user']=w.control/len(k); w['lift%']=100*(w['free/user']/w['ctrl/user']-1)
print(w.round(3))
sl=stats.linregress(w.index,w['lift%']); print('trend of lift per week: %.2f pts, p=%.3f' % (sl.slope, sl.pvalue))
