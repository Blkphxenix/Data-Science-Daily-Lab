-- ============================================================================
-- Analytical Queries 02: RFM Segmentation, Cohort Retention & MoM Trend
-- Reference Snapshot Date: 2026-12-01
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Account RFM Scoring (NTILE(4)) & Stockout Exposure by RFM Segment
-- ----------------------------------------------------------------------------
WITH account_metrics AS (
    SELECT
        a.account_id,
        a.segment_tier,
        a.region,
        CAST(julianday('2026-12-01') - julianday(MAX(f.order_date)) AS INT) AS recency_days,
        COUNT(*) AS frequency_orders,
        ROUND(SUM(f.net_revenue), 2) AS monetary_net_rev,
        ROUND(SUM(f.gross_revenue - f.net_revenue), 2) AS lost_revenue,
        SUM(CASE WHEN f.stockout_flag = 1 THEN 1 ELSE 0 END) AS stockout_orders,
        SUM(CASE WHEN f.warehouse_id = 'WH-SUR' THEN 1 ELSE 0 END) AS wh_sur_orders
    FROM dim_accounts a
    INNER JOIN fact_wholesale_orders f
        ON a.account_id = f.account_id
    GROUP BY a.account_id, a.segment_tier, a.region
),
rfm_scored AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC, account_id ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency_orders ASC, account_id ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_net_rev ASC, account_id ASC) AS m_score
    FROM account_metrics
),
rfm_segmented AS (
    SELECT
        *,
        (r_score + f_score + m_score) AS rfm_total,
        CASE
            WHEN r_score = 4 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN r_score >= 3 AND (f_score + m_score) >= 4     THEN 'Loyal_Accounts'
            WHEN r_score <= 2 AND (f_score >= 3 OR m_score >= 3) THEN 'At_Risk'
            ELSE 'Hibernating'
        END AS rfm_segment
    FROM rfm_scored
)
SELECT
    rfm_segment,
    COUNT(*) AS accounts_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS accounts_pct,
    ROUND(SUM(monetary_net_rev), 2) AS total_net_revenue,
    ROUND(100.0 * SUM(monetary_net_rev) / SUM(SUM(monetary_net_rev)) OVER (), 2) AS net_revenue_share_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency_orders), 2) AS avg_frequency,
    ROUND(AVG(monetary_net_rev), 2) AS avg_monetary_rev,
    ROUND(SUM(lost_revenue), 2) AS total_lost_revenue,
    ROUND(100.0 * SUM(stockout_orders) / SUM(frequency_orders), 2) AS segment_stockout_rate_pct,
    ROUND(100.0 * SUM(wh_sur_orders) / SUM(frequency_orders), 2) AS wh_sur_order_share_pct
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY total_net_revenue DESC;


-- ----------------------------------------------------------------------------
-- 2. Monthly Cohort Retention Matrix (M0 through M5)
-- ----------------------------------------------------------------------------
WITH cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_accounts
    FROM dim_accounts
    GROUP BY cohort_month
),
account_activity AS (
    SELECT DISTINCT
        a.cohort_month,
        f.account_id,
        SUBSTR(f.order_date, 1, 7) AS order_month,
        ((CAST(SUBSTR(f.order_date, 1, 4) AS INT) - CAST(SUBSTR(a.cohort_month, 1, 4) AS INT)) * 12)
        + (CAST(SUBSTR(f.order_date, 6, 2) AS INT) - CAST(SUBSTR(a.cohort_month, 6, 2) AS INT)) AS month_offset
    FROM dim_accounts a
    INNER JOIN fact_wholesale_orders f
        ON a.account_id = f.account_id
)
SELECT
    aa.cohort_month,
    cs.cohort_accounts,
    aa.month_offset,
    COUNT(DISTINCT aa.account_id) AS active_accounts,
    ROUND(100.0 * COUNT(DISTINCT aa.account_id) / cs.cohort_accounts, 2) AS retention_pct
FROM account_activity aa
INNER JOIN cohort_sizes cs
    ON aa.cohort_month = cs.cohort_month
WHERE aa.month_offset >= 0
GROUP BY aa.cohort_month, cs.cohort_accounts, aa.month_offset
ORDER BY aa.cohort_month ASC, aa.month_offset ASC;


-- ----------------------------------------------------------------------------
-- 3. Month-over-Month Revenue Growth & 3-Month Rolling Revenue (LAG + Window)
-- ----------------------------------------------------------------------------
WITH monthly_kpis AS (
    SELECT
        SUBSTR(order_date, 1, 7) AS order_month,
        COUNT(*) AS total_orders,
        COUNT(DISTINCT account_id) AS active_accounts,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(gross_revenue - net_revenue), 2) AS lost_revenue,
        ROUND(100.0 * SUM(units_shipped) / SUM(units_ordered), 2) AS fill_rate_pct
    FROM fact_wholesale_orders
    GROUP BY SUBSTR(order_date, 1, 7)
)
SELECT
    order_month,
    total_orders,
    active_accounts,
    net_revenue,
    LAG(net_revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        100.0 * (net_revenue - LAG(net_revenue) OVER (ORDER BY order_month))
        / NULLIF(LAG(net_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_growth_pct,
    ROUND(
        AVG(net_revenue) OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),
        2
    ) AS rolling_3m_avg_revenue,
    fill_rate_pct,
    lost_revenue
FROM monthly_kpis
ORDER BY order_month ASC;
