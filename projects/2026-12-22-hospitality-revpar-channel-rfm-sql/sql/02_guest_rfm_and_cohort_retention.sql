-- ============================================================================
-- Analytical Queries 02: Guest RFM Segmentation, Cohort Retention & MoM Trend
-- Reference Snapshot Date: 2026-12-01
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Guest RFM Scoring (NTILE(4)) & OTA / Cancellation Exposure by Segment
-- ----------------------------------------------------------------------------
WITH guest_metrics AS (
    SELECT
        g.guest_id,
        g.loyalty_tier,
        g.guest_segment,
        CAST(
            julianday('2026-12-01') - julianday(
                MAX(CASE WHEN f.reservation_status = 'Checked_Out' THEN f.checkin_date END)
            ) AS INT
        ) AS recency_days,
        SUM(CASE WHEN f.reservation_status = 'Checked_Out' THEN 1 ELSE 0 END) AS completed_stays,
        COUNT(*) AS total_bookings,
        SUM(f.cancellation_flag) AS cancelled_bookings,
        ROUND(SUM(f.net_revenue), 2) AS monetary_net_rev,
        ROUND(SUM(f.lost_revenue), 2) AS lost_revenue,
        SUM(CASE WHEN c.channel_group = 'OTA' THEN 1 ELSE 0 END) AS ota_bookings
    FROM dim_guests g
    INNER JOIN fact_reservations f
        ON g.guest_id = f.guest_id
    INNER JOIN dim_channels c
        ON f.channel_id = c.channel_id
    GROUP BY g.guest_id, g.loyalty_tier, g.guest_segment
),
rfm_scored AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC, guest_id ASC) AS r_score,
        NTILE(4) OVER (ORDER BY completed_stays ASC, guest_id ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary_net_rev ASC, guest_id ASC) AS m_score
    FROM guest_metrics
),
rfm_segmented AS (
    SELECT
        *,
        (r_score + f_score + m_score) AS rfm_total,
        CASE
            WHEN r_score = 4 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN r_score >= 3 AND (f_score + m_score) >= 4     THEN 'Loyal_Guests'
            WHEN r_score <= 2 AND (f_score >= 3 OR m_score >= 3) THEN 'At_Risk'
            ELSE 'Hibernating'
        END AS rfm_segment
    FROM rfm_scored
)
SELECT
    rfm_segment,
    COUNT(*) AS guests_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS guests_pct,
    ROUND(SUM(monetary_net_rev), 2) AS total_net_revenue,
    ROUND(100.0 * SUM(monetary_net_rev) / NULLIF(SUM(SUM(monetary_net_rev)) OVER (), 0), 2) AS net_revenue_share_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(completed_stays), 2) AS avg_completed_stays,
    ROUND(AVG(monetary_net_rev), 2) AS avg_monetary_rev,
    ROUND(SUM(lost_revenue), 2) AS total_lost_revenue,
    ROUND(100.0 * SUM(cancelled_bookings) / NULLIF(SUM(total_bookings), 0), 2) AS cancellation_rate_pct,
    ROUND(100.0 * SUM(ota_bookings) / NULLIF(SUM(total_bookings), 0), 2) AS ota_booking_share_pct
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY total_net_revenue DESC;


-- ----------------------------------------------------------------------------
-- 2. Monthly Guest Cohort Retention Matrix (Completed Stays M0 through M5)
-- ----------------------------------------------------------------------------
WITH cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_guests
    FROM dim_guests
    GROUP BY cohort_month
),
guest_activity AS (
    SELECT DISTINCT
        g.cohort_month,
        f.guest_id,
        SUBSTR(f.checkin_date, 1, 7) AS stay_month,
        ((CAST(SUBSTR(f.checkin_date, 1, 4) AS INT) - CAST(SUBSTR(g.cohort_month, 1, 4) AS INT)) * 12)
        + (CAST(SUBSTR(f.checkin_date, 6, 2) AS INT) - CAST(SUBSTR(g.cohort_month, 6, 2) AS INT)) AS month_offset
    FROM dim_guests g
    INNER JOIN fact_reservations f
        ON g.guest_id = f.guest_id
    WHERE f.reservation_status = 'Checked_Out'
)
SELECT
    ga.cohort_month,
    cs.cohort_guests,
    ga.month_offset,
    COUNT(DISTINCT ga.guest_id) AS active_guests,
    ROUND(100.0 * COUNT(DISTINCT ga.guest_id) / NULLIF(cs.cohort_guests, 0), 2) AS retention_pct
FROM guest_activity ga
INNER JOIN cohort_sizes cs
    ON ga.cohort_month = cs.cohort_month
WHERE ga.month_offset >= 0
GROUP BY ga.cohort_month, cs.cohort_guests, ga.month_offset
ORDER BY ga.cohort_month ASC, ga.month_offset ASC;


-- ----------------------------------------------------------------------------
-- 3. Monthly Revenue Trend, MoM Growth (LAG) & 3-Month Rolling Average
-- ----------------------------------------------------------------------------
WITH monthly_kpis AS (
    SELECT
        SUBSTR(checkin_date, 1, 7) AS stay_month,
        COUNT(*) AS total_bookings,
        SUM(CASE WHEN reservation_status = 'Checked_Out' THEN 1 ELSE 0 END) AS completed_stays,
        COUNT(DISTINCT CASE WHEN reservation_status = 'Checked_Out' THEN guest_id END) AS active_guests,
        ROUND(SUM(realized_room_revenue + ancillary_revenue), 2) AS realized_gross_revenue,
        ROUND(SUM(commission_cost), 2) AS commission_cost,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(lost_revenue), 2) AS lost_revenue,
        ROUND(100.0 * SUM(cancellation_flag) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct
    FROM fact_reservations
    GROUP BY SUBSTR(checkin_date, 1, 7)
)
SELECT
    stay_month,
    total_bookings,
    completed_stays,
    active_guests,
    realized_gross_revenue,
    commission_cost,
    net_revenue,
    LAG(net_revenue) OVER (ORDER BY stay_month) AS prev_month_net_rev,
    ROUND(
        100.0 * (net_revenue - LAG(net_revenue) OVER (ORDER BY stay_month))
        / NULLIF(LAG(net_revenue) OVER (ORDER BY stay_month), 0),
        2
    ) AS mom_net_rev_change_pct,
    ROUND(
        AVG(net_revenue) OVER (
            ORDER BY stay_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3m_avg_net_rev,
    lost_revenue,
    cancellation_rate_pct
FROM monthly_kpis
ORDER BY stay_month ASC;
