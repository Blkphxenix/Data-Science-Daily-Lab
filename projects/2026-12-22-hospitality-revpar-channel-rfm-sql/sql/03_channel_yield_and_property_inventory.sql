-- ============================================================================
-- Analytical Queries 03: Channel Net Yield, Property KPIs & Pareto Leakage
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Channel Net Yield, Commission Leakage & Cancellation Diagnostics
-- ----------------------------------------------------------------------------
WITH channel_agg AS (
    SELECT
        c.channel_id,
        c.channel_name,
        c.channel_group,
        ROUND(100.0 * c.commission_rate, 2) AS commission_rate_pct,
        COUNT(*) AS total_bookings,
        SUM(CASE WHEN f.reservation_status = 'Checked_Out' THEN 1 ELSE 0 END) AS completed_stays,
        SUM(f.cancellation_flag) AS cancelled_bookings,
        ROUND(100.0 * SUM(f.cancellation_flag) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct,
        ROUND(AVG(f.booking_lead_days), 1) AS avg_lead_days,
        ROUND(SUM(f.booked_gross_revenue), 2) AS booked_gross_revenue,
        ROUND(SUM(f.realized_room_revenue), 2) AS realized_room_revenue,
        ROUND(SUM(f.ancillary_revenue), 2) AS ancillary_revenue,
        ROUND(SUM(f.commission_cost), 2) AS commission_cost,
        ROUND(SUM(f.net_revenue), 2) AS net_revenue,
        ROUND(SUM(f.lost_revenue), 2) AS lost_revenue,
        ROUND(AVG(f.guest_nps), 2) AS avg_guest_nps
    FROM dim_channels c
    INNER JOIN fact_reservations f
        ON c.channel_id = f.channel_id
    GROUP BY c.channel_id, c.channel_name, c.channel_group, c.commission_rate
)
SELECT
    *,
    ROUND(100.0 * net_revenue / NULLIF(booked_gross_revenue, 0), 2) AS net_capture_vs_booked_pct,
    ROUND(100.0 * net_revenue / NULLIF(realized_room_revenue + ancillary_revenue, 0), 2) AS net_yield_on_realized_pct,
    ROUND(100.0 * net_revenue / NULLIF(SUM(net_revenue) OVER (), 0), 2) AS net_revenue_share_pct,
    ROUND(100.0 * lost_revenue / NULLIF(SUM(lost_revenue) OVER (), 0), 2) AS lost_revenue_share_pct
FROM channel_agg
ORDER BY net_revenue DESC;


-- ----------------------------------------------------------------------------
-- 2. Property Performance, Realized Room Nights & Window Ranking (RANK)
-- ----------------------------------------------------------------------------
WITH property_agg AS (
    SELECT
        p.property_id,
        p.property_name,
        p.property_tier,
        p.region,
        p.total_rooms,
        COUNT(*) AS total_bookings,
        SUM(CASE WHEN f.reservation_status = 'Checked_Out' THEN 1 ELSE 0 END) AS completed_stays,
        SUM(f.cancellation_flag) AS cancelled_bookings,
        ROUND(100.0 * SUM(f.cancellation_flag) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct,
        SUM(CASE WHEN f.reservation_status = 'Checked_Out' THEN f.nights_booked * f.rooms_count ELSE 0 END) AS realized_room_nights,
        ROUND(
            SUM(f.realized_room_revenue)
            / NULLIF(SUM(CASE WHEN f.reservation_status = 'Checked_Out' THEN f.nights_booked * f.rooms_count ELSE 0 END), 0),
            2
        ) AS realized_adr_usd,
        ROUND(SUM(f.realized_room_revenue + f.ancillary_revenue), 2) AS realized_total_gross,
        ROUND(SUM(f.commission_cost), 2) AS commission_cost,
        ROUND(SUM(f.net_revenue), 2) AS net_revenue,
        ROUND(SUM(f.lost_revenue), 2) AS lost_revenue,
        ROUND(100.0 * SUM(CASE WHEN c.channel_group = 'OTA' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS ota_booking_share_pct,
        ROUND(AVG(f.guest_nps), 2) AS avg_guest_nps
    FROM dim_properties p
    INNER JOIN fact_reservations f
        ON p.property_id = f.property_id
    INNER JOIN dim_channels c
        ON f.channel_id = c.channel_id
    GROUP BY p.property_id, p.property_name, p.property_tier, p.region, p.total_rooms
)
SELECT
    RANK() OVER (ORDER BY net_revenue DESC) AS net_rev_rank,
    *,
    ROUND(net_revenue / (total_rooms * 183.0), 2) AS net_revpar_usd,
    ROUND(100.0 * (lost_revenue + commission_cost) / NULLIF(SUM(lost_revenue + commission_cost) OVER (), 0), 2) AS total_leakage_share_pct
FROM property_agg
ORDER BY net_rev_rank ASC;


-- ----------------------------------------------------------------------------
-- 3. Property x Channel Revenue Leakage Pareto (Cancellations + Commissions)
-- ----------------------------------------------------------------------------
WITH pair_leakage AS (
    SELECT
        p.property_id,
        c.channel_id,
        c.channel_group,
        COUNT(*) AS bookings,
        SUM(f.cancellation_flag) AS cancellations,
        ROUND(100.0 * SUM(f.cancellation_flag) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct,
        ROUND(SUM(f.lost_revenue), 2) AS lost_cancellation_rev,
        ROUND(SUM(f.commission_cost), 2) AS commission_cost,
        ROUND(SUM(f.lost_revenue + f.commission_cost), 2) AS total_leakage_usd,
        ROUND(SUM(f.net_revenue), 2) AS net_revenue
    FROM fact_reservations f
    INNER JOIN dim_properties p
        ON f.property_id = p.property_id
    INNER JOIN dim_channels c
        ON f.channel_id = c.channel_id
    GROUP BY p.property_id, c.channel_id, c.channel_group
),
pareto_calc AS (
    SELECT
        *,
        ROUND(
            100.0 * SUM(total_leakage_usd) OVER (
                ORDER BY total_leakage_usd DESC, property_id ASC, channel_id ASC
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            ) / NULLIF(SUM(total_leakage_usd) OVER (), 0),
            2
        ) AS cumulative_leakage_pct
    FROM pair_leakage
)
SELECT
    RANK() OVER (ORDER BY total_leakage_usd DESC, property_id ASC, channel_id ASC) AS leakage_rank,
    *,
    CASE
        WHEN cumulative_leakage_pct <= 80.0 THEN 'A'
        WHEN cumulative_leakage_pct <= 95.0 THEN 'B'
        ELSE 'C'
    END AS pareto_class
FROM pareto_calc
ORDER BY leakage_rank ASC;


-- ----------------------------------------------------------------------------
-- 4. Booking Lead-Time Window & Cancellation Risk Profile
-- ----------------------------------------------------------------------------
WITH lead_bucketed AS (
    SELECT
        CASE
            WHEN booking_lead_days <= 7 THEN '01_0_to_7_days'
            WHEN booking_lead_days <= 29 THEN '02_8_to_29_days'
            ELSE '03_30_plus_days'
        END AS lead_time_bucket,
        c.channel_group,
        f.cancellation_flag,
        f.booked_gross_revenue,
        f.lost_revenue,
        f.net_revenue
    FROM fact_reservations f
    INNER JOIN dim_channels c
        ON f.channel_id = c.channel_id
)
SELECT
    lead_time_bucket,
    COUNT(*) AS bookings,
    SUM(cancellation_flag) AS cancelled_bookings,
    ROUND(100.0 * SUM(cancellation_flag) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN channel_group = 'OTA' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS ota_share_pct,
    ROUND(SUM(booked_gross_revenue), 2) AS booked_gross_revenue,
    ROUND(SUM(lost_revenue), 2) AS lost_revenue,
    ROUND(SUM(net_revenue), 2) AS net_revenue
FROM lead_bucketed
GROUP BY lead_time_bucket
ORDER BY lead_time_bucket ASC;
