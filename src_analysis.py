
"""Reproducible Zippto Night Owl cleaning and analysis.
Place the nine source files in data/raw/ and run: python src_analysis.py
"""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
assignment = pd.read_csv(RAW / "experiment_assignment.csv")
rider_costs = pd.read_csv(RAW / "cost_rider_by_hour.csv")
cost_sheet = json.loads((RAW / "cost_sheet.json").read_text())

# Preserve the raw UTC count before any cleaning.
raw_utc_rows = int(orders["created_at"].astype(str).str.endswith("Z").sum())

# Timestamps ending in Z are UTC; timestamps without Z are already local IST.
utc_mask = orders["created_at"].astype(str).str.endswith("Z")
orders["created_ist"] = pd.NaT
orders.loc[utc_mask, "created_ist"] = (
    pd.to_datetime(orders.loc[utc_mask, "created_at"], utc=True)
      .dt.tz_convert("Asia/Kolkata").dt.tz_localize(None).values
)
orders.loc[~utc_mask, "created_ist"] = pd.to_datetime(
    orders.loc[~utc_mask, "created_at"], format="mixed"
).values
orders["created_ist"] = pd.to_datetime(orders["created_ist"])

city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
orders["city_clean"] = orders["city"].astype(str).str.strip().str.lower().map(city_map)
if orders["city_clean"].isna().any():
    raise ValueError("Unmapped city values found; inspect before proceeding.")

# The paired duplicate IDs have matching business fields and identical normalized IST times.
duplicate_rows_removed = int(orders.duplicated("order_id").sum())
orders["source_priority"] = orders["source_system"].map({"app": 0, "legacy_pos": 1}).fillna(2)
clean = (orders.sort_values("source_priority")
               .drop_duplicates("order_id", keep="first")
               .copy())
clean = clean[~clean["is_test"].astype(bool)].copy()
clean["hour"] = clean["created_ist"].dt.hour
clean["is_night"] = clean["hour"].between(0, 3)

delivered = clean[clean["status"].eq("DELIVERED")].copy()
launch = pd.Timestamp("2026-09-28 00:00:00")
since = delivered[delivered["created_ist"].ge(launch)].copy()

# Refund rows use an order_id ending in -R; link to the original delivered order.
refunds = clean[clean["status"].eq("REFUNDED")].copy()
refunds["base_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
refund_link = refunds.merge(
    delivered[["order_id", "created_ist", "city_clean", "is_night", "gmv"]],
    left_on="base_order_id", right_on="order_id",
    suffixes=("_refund", "_order"), validate="many_to_one"
)
refund_by_order = refund_link.groupby("order_id_order")["gmv_refund"].sum().abs()
since["refund_gmv"] = since["order_id"].map(refund_by_order).fillna(0.0)
since["net_gmv"] = since["gmv"] - since["refund_gmv"]

night_costs = rider_costs.set_index("hour")["rider_cost_per_order"]
since["rider_cost"] = since["hour"].map(night_costs)
gross_margin = float(cost_sheet["gross_margin_on_goods"])
packaging = float(cost_sheet["packaging_cost_per_order"])
night_store_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
since["net_revenue"] = gross_margin * (
    since["gmv"] - since["discount"] - since["refund_gmv"]
) + since["delivery_fee"]
since["base_contribution"] = since["net_revenue"] - since["rider_cost"] - packaging

night = since[since["is_night"]].copy()
day = since[~since["is_night"]].copy()
last_day = delivered["created_ist"].max().normalize()
nights = pd.date_range(launch.normalize(), last_day, freq="D")
night_enabled = stores[stores["night_enabled"].astype(bool)].copy()
fixed_night_cost_total = len(nights) * len(night_enabled) * night_store_cost
night_cm = (night["base_contribution"].sum() - fixed_night_cost_total) / len(night)
day_cm = day["base_contribution"].mean()

# Refunds are attributed to the original order's date, city and day/night band.
refund_since = refund_link[refund_link["created_ist_order"].ge(launch)].copy()
city_refunds = -refund_since.groupby("city_clean_order")["gmv_refund"].sum()
city_gmv = since.groupby("city_clean")["gmv"].sum().sub(city_refunds, fill_value=0)

night_customers = night.groupby("customer_id").size()
assignment_users = assignment[["customer_id", "experiment_group"]].copy()
assignment_users["night_orders"] = assignment_users["customer_id"].map(
    night.groupby("customer_id").size()
).fillna(0).astype(int)
exp = assignment_users.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    night_orders=("night_orders", "sum"),
    orders_per_user=("night_orders", "mean")
).reset_index()
free = float(exp.loc[exp.experiment_group.eq("free_delivery"), "orders_per_user"].iloc[0])
control = float(exp.loc[exp.experiment_group.eq("control"), "orders_per_user"].iloc[0])
lift_pct = (free / control - 1) * 100

a = assignment_users.loc[assignment_users.experiment_group.eq("free_delivery"), "night_orders"].to_numpy()
b = assignment_users.loc[assignment_users.experiment_group.eq("control"), "night_orders"].to_numpy()
test = stats.ttest_ind(a, b, equal_var=False)
diff = a.mean() - b.mean()
se = np.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
df = (a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))**2 / (
    (a.var(ddof=1)/len(a))**2/(len(a)-1) +
    (b.var(ddof=1)/len(b))**2/(len(b)-1)
)
ci95 = [float(diff - stats.t.ppf(.975, df)*se),
        float(diff + stats.t.ppf(.975, df)*se)]

city_night = night.groupby("city_clean").agg(
    night_orders=("order_id", "size"),
    base_contribution=("base_contribution", "sum")
)
enabled_per_city = night_enabled.groupby("city")["store_id"].nunique()
city_night["fixed_cost"] = city_night.index.map(enabled_per_city).fillna(0) * len(nights) * night_store_cost
city_night["cm_per_night_order"] = (
    city_night["base_contribution"] - city_night["fixed_cost"]
) / city_night["night_orders"]

metrics = {
    "raw_order_rows": int(len(orders)),
    "duplicate_order_rows_removed": duplicate_rows_removed,
    "raw_utc_rows": raw_utc_rows,
    "cleaned_delivered_orders_all_weeks": int(len(delivered)),
    "since_launch_delivered_orders": int(len(since)),
    "night_orders_since_launch": int(len(night)),
    "night_order_share_pct": float(len(night)/len(since)*100),
    "night_aov_inr": float(night["gmv"].mean()),
    "day_aov_inr": float(day["gmv"].mean()),
    "night_on_time_pct": float((night["delivered_minutes"] <= night["promised_minutes"]).mean()*100),
    "day_on_time_pct": float((day["delivered_minutes"] <= day["promised_minutes"]).mean()*100),
    "night_contribution_margin_per_order_inr": float(night_cm),
    "day_contribution_margin_per_order_inr": float(day_cm),
    "night_store_cost_total_inr": float(fixed_night_cost_total),
    "night_repeat_rate_pct": float((night_customers >= 2).mean()*100),
    "night_refund_rate_pct": float((-refund_since.loc[refund_since["is_night_order"], "gmv_refund"].sum())/night["gmv"].sum()*100),
    "day_refund_rate_pct": float((-refund_since.loc[~refund_since["is_night_order"], "gmv_refund"].sum())/day["gmv"].sum()*100),
    "experiment_free_delivery_orders_per_user": free,
    "experiment_control_orders_per_user": control,
    "experiment_lift_pct": float(lift_pct),
    "experiment_difference_ci95": ci95,
    "experiment_welch_pvalue": float(test.pvalue),
    "net_gmv_by_city_inr": {k: float(v) for k, v in city_gmv.sort_values(ascending=False).items()},
    "night_cm_by_city_inr": {k: float(v) for k, v in city_night["cm_per_night_order"].items()},
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
delivered.to_csv(OUT / "cleaned_delivered_all_weeks.csv", index=False)
since.to_csv(OUT / "cleaned_delivered_since_launch.csv", index=False)
refund_since.to_csv(OUT / "linked_refunds_since_launch.csv", index=False)
city_night.to_csv(OUT / "night_city_unit_economics.csv")
city_gmv.rename("net_gmv_inr").to_csv(OUT / "net_gmv_by_city.csv")
city_summary = city_gmv.rename("net_gmv_inr").to_frame().join(city_night[["night_orders", "cm_per_night_order"]].rename(columns={"cm_per_night_order":"night_contribution_margin_per_order_inr"}), how="left").reset_index()
city_summary.rename(columns={"city_clean":"city"}).to_csv(OUT / "city_summary.csv", index=False)
exp.to_csv(OUT / "experiment_summary.csv", index=False)
print(json.dumps(metrics, indent=2))
