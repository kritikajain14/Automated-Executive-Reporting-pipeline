"""
run_kpis.py
Runs the KPI queries from sql/kpi_queries.sql against data/sales.db and
packages the results into a single JSON object. This JSON is what gets
handed to the Gemini API step (generate_narrative.py) as its data source --
the model never sees raw rows, only pre-computed, verified numbers.
"""
import sqlite3
import json
import pandas as pd

conn = sqlite3.connect("output/sales.db")

def q(sql):
    return pd.read_sql_query(sql, conn)

latest_week = q("SELECT MAX(week_num) AS w FROM weekly_sales")["w"][0]

wow = q(f"""
    WITH weekly_totals AS (
        SELECT week_num, SUM(revenue) AS total_revenue
        FROM weekly_sales GROUP BY week_num
    ),
    latest_two AS (SELECT * FROM weekly_totals ORDER BY week_num DESC LIMIT 2)
    SELECT
        (SELECT total_revenue FROM latest_two ORDER BY week_num DESC LIMIT 1) AS latest_week_revenue,
        (SELECT total_revenue FROM latest_two ORDER BY week_num ASC LIMIT 1)  AS prior_week_revenue,
        ROUND(((SELECT total_revenue FROM latest_two ORDER BY week_num DESC LIMIT 1) -
               (SELECT total_revenue FROM latest_two ORDER BY week_num ASC LIMIT 1)) * 100.0 /
              (SELECT total_revenue FROM latest_two ORDER BY week_num ASC LIMIT 1), 2) AS wow_pct_change
""")

region_perf = q(f"""
    WITH region_latest AS (
        SELECT region, SUM(revenue) AS latest_week_revenue
        FROM weekly_sales WHERE week_num = {latest_week} GROUP BY region
    ),
    region_baseline AS (
        SELECT region, AVG(weekly_rev) AS avg_4wk_revenue FROM (
            SELECT region, week_num, SUM(revenue) AS weekly_rev
            FROM weekly_sales
            WHERE week_num BETWEEN {latest_week - 4} AND {latest_week - 1}
            GROUP BY region, week_num
        ) GROUP BY region
    )
    SELECT l.region, ROUND(l.latest_week_revenue,2) AS latest_week_revenue,
           ROUND(b.avg_4wk_revenue,2) AS trailing_4wk_avg,
           ROUND((l.latest_week_revenue - b.avg_4wk_revenue) * 100.0 / b.avg_4wk_revenue, 2) AS pct_vs_trailing_avg
    FROM region_latest l JOIN region_baseline b ON l.region = b.region
    ORDER BY pct_vs_trailing_avg ASC
""")

category_totals = q("""
    SELECT category, ROUND(SUM(revenue),2) AS total_revenue
    FROM weekly_sales GROUP BY category ORDER BY total_revenue DESC
""")

marketing_eff = q("""
    SELECT region, ROUND(SUM(revenue),2) AS total_revenue,
           ROUND(SUM(marketing_spend),2) AS total_marketing_spend,
           ROUND(SUM(revenue)*1.0/SUM(marketing_spend),2) AS revenue_per_marketing_dollar
    FROM weekly_sales GROUP BY region ORDER BY revenue_per_marketing_dollar DESC
""")

anomalies = q("""
    WITH region_week AS (
        SELECT region, week_num, SUM(revenue) AS weekly_rev
        FROM weekly_sales GROUP BY region, week_num
    ),
    with_trailing_avg AS (
        SELECT a.region, a.week_num, a.weekly_rev,
        (SELECT AVG(b.weekly_rev) FROM region_week b
         WHERE b.region = a.region AND b.week_num BETWEEN a.week_num-4 AND a.week_num-1) AS trailing_avg
        FROM region_week a
    )
    SELECT region, week_num, ROUND(weekly_rev,2) AS weekly_rev, ROUND(trailing_avg,2) AS trailing_avg,
           ROUND((weekly_rev-trailing_avg)*100.0/trailing_avg,2) AS pct_deviation
    FROM with_trailing_avg
    WHERE trailing_avg IS NOT NULL AND (weekly_rev-trailing_avg)*100.0/trailing_avg < -15
    ORDER BY pct_deviation ASC
""")

summary = {
    "report_week": int(latest_week),
    "wow_change": wow.to_dict(orient="records")[0],
    "region_performance": region_perf.to_dict(orient="records"),
    "category_totals": category_totals.to_dict(orient="records"),
    "marketing_efficiency": marketing_eff.to_dict(orient="records"),
    "anomalies_detected": anomalies.to_dict(orient="records"),
}

with open("output/kpi_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
conn.close()
