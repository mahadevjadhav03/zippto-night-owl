import pandas as pd, streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet("data/orders_clean.parquet")

df = load()
st.title("Zippto Night Owl: are late-night orders making or losing money?")
st.caption("Cleaned, delivered orders since launch (28 Sep 2026, IST). Margin includes night store cost spread over each store's night orders.")

with st.sidebar:
    st.header("Filters")
    cities = st.multiselect("City", sorted(df.city.unique()), default=sorted(df.city.unique()))
    bands = st.multiselect("Hour band", sorted(df.hour_band.unique()), default=sorted(df.hour_band.unique()))
    weeks = st.slider("Launch week", int(df.week.min()), int(df.week.max()), (int(df.week.min()), int(df.week.max())))
    groups = st.multiselect("Experiment group", sorted(df.exp_group.unique()), default=sorted(df.exp_group.unique()))

f = df[df.city.isin(cities) & df.hour_band.isin(bands) & df.week.between(*weeks) & df.exp_group.isin(groups)]
if f.empty:
    st.warning("No orders for this filter."); st.stop()

cust = f.groupby("customer_id").size()
k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV (INR)", f"{f.gmv.sum():,.0f}")
k[2].metric("AOV", f"{f.gmv.mean():,.0f}")
k[3].metric("Margin / order", f"{f.cm.mean():,.1f}")
k[4].metric("Repeat rate (2+ orders)", f"{100*(cust>=2).mean():.1f}%")
k[5].metric("On-time %", f"{100*f.on_time.mean():.1f}%")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Margin per order by hour band")
    st.bar_chart(f.groupby("hour_band").cm.mean())
with c2:
    st.subheader("Orders per week")
    st.line_chart(f.groupby(["week", "daypart"]).size().unstack(fill_value=0))

c3, c4 = st.columns(2)
with c3:
    st.subheader("Margin per order: city x daypart")
    st.dataframe(f.pivot_table(index="city", columns="daypart", values="cm", aggfunc="mean").round(1))
with c4:
    st.subheader("Weekly orders by experiment group (night)")
    n = f[(f.daypart == "night") & (f.exp_group != "none")]
    st.line_chart(n.groupby(["week", "exp_group"]).size().unstack(fill_value=0))

st.subheader("Drill-down: stores")
st.dataframe(f.groupby(["city", "store_id", "daypart"]).agg(orders=("order_id", "count"), gmv=("gmv", "sum"),
    margin_per_order=("cm", "mean"), on_time=("on_time", "mean")).round(2).reset_index(), width="stretch")
