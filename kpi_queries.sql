-- ============================================================
-- kpi_queries.sql
-- KPI logic for the NovaWell Weekly Executive Report.
-- Table: weekly_sales(week_start, week_num, region, category,
--                      revenue, units_sold, marketing_spend)
-- ============================================================

-- 1. TOTAL REVENUE + WEEK-OVER-WEEK CHANGE (most recent week vs prior week)
WITH weekly_totals AS (
    SELECT week_num, week_start, SUM(revenue) AS total_revenue
    FROM weekly_sales
    GROUP BY week_num, week_start
),
latest_two AS (
    SELECT * FROM weekly_totals ORDER BY week_num DESC LIMIT 2
)
SELECT
    (SELECT total_revenue FROM latest_two ORDER BY week_num DESC LIMIT 1) AS latest_week_revenue,
    (SELECT total_revenue FROM latest_two ORDER BY week_num ASC LIMIT 1)  AS prior_week_revenue,
    ROUND(
        (
            (SELECT total_revenue FROM latest_two ORDER BY week_num DESC LIMIT 1) -
            (SELECT total_revenue FROM latest_two ORDER BY week_num ASC LIMIT 1)
        ) * 100.0 /
        (SELECT total_revenue FROM latest_two ORDER BY week_num ASC LIMIT 1)
    , 2) AS wow_pct_change;

-- 2. REGION PERFORMANCE: latest week vs trailing 4-week average, ranked
WITH region_latest AS (
    SELECT region, SUM(revenue) AS latest_week_revenue
    FROM weekly_sales
    WHERE week_num = (SELECT MAX(week_num) FROM weekly_sales)
    GROUP BY region
),
region_baseline AS (
    SELECT region, AVG(weekly_rev) AS avg_4wk_revenue
    FROM (
        SELECT region, week_num, SUM(revenue) AS weekly_rev
        FROM weekly_sales
        WHERE week_num BETWEEN (SELECT MAX(week_num) FROM weekly_sales) - 4
                            AND (SELECT MAX(week_num) FROM weekly_sales) - 1
        GROUP BY region, week_num
    )
    GROUP BY region
)
SELECT
    l.region,
    ROUND(l.latest_week_revenue, 2)  AS latest_week_revenue,
    ROUND(b.avg_4wk_revenue, 2)      AS trailing_4wk_avg,
    ROUND((l.latest_week_revenue - b.avg_4wk_revenue) * 100.0 / b.avg_4wk_revenue, 2) AS pct_vs_trailing_avg
FROM region_latest l
JOIN region_baseline b ON l.region = b.region
ORDER BY pct_vs_trailing_avg ASC;   -- worst performer first (flags anomalies)

-- 3. TOP / BOTTOM CATEGORY BY TOTAL REVENUE (full period)
SELECT category, ROUND(SUM(revenue), 2) AS total_revenue
FROM weekly_sales
GROUP BY category
ORDER BY total_revenue DESC;

-- 4. MARKETING EFFICIENCY: revenue generated per $1 of marketing spend, by region
SELECT
    region,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(marketing_spend), 2) AS total_marketing_spend,
    ROUND(SUM(revenue) * 1.0 / SUM(marketing_spend), 2) AS revenue_per_marketing_dollar
FROM weekly_sales
GROUP BY region
ORDER BY revenue_per_marketing_dollar DESC;

-- 5. ANOMALY FLAG: any region-week where revenue fell >15% below that region's
--    own trailing 4-week average (used to auto-detect what the narrative should explain)
WITH region_week AS (
    SELECT region, week_num, SUM(revenue) AS weekly_rev
    FROM weekly_sales
    GROUP BY region, week_num
),
with_trailing_avg AS (
    SELECT
        a.region, a.week_num, a.weekly_rev,
        (SELECT AVG(b.weekly_rev) FROM region_week b
         WHERE b.region = a.region AND b.week_num BETWEEN a.week_num - 4 AND a.week_num - 1
        ) AS trailing_avg
    FROM region_week a
)
SELECT region, week_num, ROUND(weekly_rev, 2) AS weekly_rev, ROUND(trailing_avg, 2) AS trailing_avg,
       ROUND((weekly_rev - trailing_avg) * 100.0 / trailing_avg, 2) AS pct_deviation
FROM with_trailing_avg
WHERE trailing_avg IS NOT NULL
  AND (weekly_rev - trailing_avg) * 100.0 / trailing_avg < -15
ORDER BY pct_deviation ASC;
