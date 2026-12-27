
import json
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.title("Zippto Night Owl | Night Delivery Performance")
st.caption("Analysis window: 28 Sep–22 Nov 2026 IST. All values are based on cleaned, delivered orders.")

m = json.loads((R / "metrics.json").read_text())
city = pd.read_csv(R / "city_summary.csv")
exp = pd.read_csv(R / "experiment_summary.csv")

c1,c2,c3,c4 = st.columns(4)
c1.metric("Clean delivered orders", f"{m['cleaned_delivered_orders_all_weeks']:,}")
c2.metric("Night order share", f"{m['night_order_share_pct']:.2f}%")
c3.metric("Night contribution/order", f"₹{m['night_contribution_margin_per_order_inr']:.2f}")
c4.metric("Day contribution/order", f"₹{m['day_contribution_margin_per_order_inr']:.2f}")

st.subheader("Net GMV by city")
st.bar_chart(city.set_index("city")["net_gmv_inr"])
st.subheader("Night contribution margin per order by city")
st.bar_chart(city.set_index("city")["night_contribution_margin_per_order_inr"])

st.subheader("Night vs day")
left,right = st.columns(2)
left.metric("Night AOV", f"₹{m['night_aov_inr']:.2f}")
left.metric("Night on-time", f"{m['night_on_time_pct']:.2f}%")
right.metric("Day AOV", f"₹{m['day_aov_inr']:.2f}")
right.metric("Day on-time", f"{m['day_on_time_pct']:.2f}%")

st.subheader("Free-delivery experiment")
st.dataframe(exp, use_container_width=True)
st.write(f"Night orders per assigned user increased by **{m['experiment_lift_pct']:.2f}%** in the free-delivery group.")
st.write(f"Welch t-test p-value: `{m['experiment_welch_pvalue']:.3g}`")
st.write(f"95% CI for mean orders/user difference: `{m['experiment_difference_ci95']}`")

st.subheader("Refund rates")
st.write(f"Night: **{m['night_refund_rate_pct']:.2f}%** | Day: **{m['day_refund_rate_pct']:.2f}%**")
st.info("Interpretation: the free-delivery experiment increased night order frequency, but average night contribution margin remains negative after night-store fixed costs. Improve unit economics before broad expansion.")
