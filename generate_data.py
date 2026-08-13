"""
generate_data.py
Creates a synthetic weekly sales dataset for 'NovaWell' (a fictional D2C
wellness/skincare brand) to demo the Executive Reporting Pipeline.

In a real client engagement this script wouldn't exist -- you'd load their
POS/CRM export instead. It only exists here so the portfolio project has
believable, structured data to run SQL and the AI narrative against.

A deliberate anomaly is seeded: Northeast region revenue drops for a 6-week
window due to a simulated distributor disruption. This gives the narrative
something real and explainable to catch, instead of just describing noise.
"""
import numpy as np
import pandas as pd
import os
import sqlite3

np.random.seed(42)

REGIONS = ["Northeast", "Midwest", "South", "West"]
CATEGORIES = ["Skincare", "Haircare", "Wellness", "Fragrance"]

REGION_BASE = {"Northeast": 42000, "Midwest": 31000, "South": 36000, "West": 39000}
CATEGORY_SHARE = {"Skincare": 0.38, "Haircare": 0.24, "Wellness": 0.21, "Fragrance": 0.17}

N_WEEKS = 26
start = pd.Timestamp("2026-02-02")  # first Monday
weeks = [start + pd.Timedelta(weeks=i) for i in range(N_WEEKS)]

# Anomaly window: weeks 18-23 (0-indexed), Northeast only
ANOMALY_START, ANOMALY_END = 18, 23

rows = []
for wi, wk in enumerate(weeks):
    for region in REGIONS:
        trend = 1 + 0.003 * wi  # mild organic growth over the period
        seasonal_noise = np.random.normal(1.0, 0.05)

        anomaly = 1.0
        if region == "Northeast" and ANOMALY_START <= wi <= ANOMALY_END:
            anomaly = 0.77  # ~23% down during the disruption window

        region_week_rev = REGION_BASE[region] * trend * seasonal_noise * anomaly

        for cat in CATEGORIES:
            cat_noise = np.random.normal(1.0, 0.06)
            revenue = round(region_week_rev * CATEGORY_SHARE[cat] * cat_noise, 2)
            revenue = max(revenue, 500)
            units_sold = int(revenue / np.random.uniform(18, 26))
            marketing_spend = round(revenue * np.random.uniform(0.08, 0.14), 2)

            rows.append({
                "week_start": wk.date().isoformat(),
                "week_num": wi + 1,
                "region": region,
                "category": cat,
                "revenue": revenue,
                "units_sold": units_sold,
                "marketing_spend": marketing_spend,
            })

os.makedirs("output", exist_ok=True)
df = pd.DataFrame(rows)

csv_path = "output/weekly_sales.csv"
# save csv #
df.to_csv(csv_path, index=False)
print(f"Generated {len(df)} rows | {df['week_start'].nunique()} weeks | "
      f"{df['region'].nunique()} regions | {df['category'].nunique()} categories")
print(df.head(8).to_string(index=False))


#Create SQLite database

db_path = "output/sales.db"

conn = sqlite3.connect(db_path)

df.to_sql(
    "weekly_sales",
    conn,
    if_exists="replace",
    index=False
)

conn.close()

# Confirmation
# ---------------------------------------------------------

print(
    f"Generated {len(df)} rows | "
    f"{df['week_start'].nunique()} weeks | "
    f"{df['region'].nunique()} regions | "
    f"{df['category'].nunique()} categories"
)

print(f"CSV created: {csv_path}")
print(f"SQLite database created: {db_path}")
print("SQLite table created: weekly_sales")

print("\nFirst 8 rows:")
print(df.head(8).to_string(index=False))