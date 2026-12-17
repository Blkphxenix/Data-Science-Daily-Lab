-- ============================================================================
-- Analytical Queries 03: Warehouse Fill Rate, SKU Pareto ABC & Stockout Risk
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Warehouse Fulfillment, Lead Time, OTIF & Lost Revenue Concentration
-- ----------------------------------------------------------------------------
WITH wh_agg AS (
    SELECT
        w.warehouse_id,
        w.warehouse_name,
        w.region,
        COUNT(*) AS total_orders,
        SUM(f.units_ordered) AS units_ordered,
        SUM(f.units_shipped) AS units_shipped,
        SUM(f.backorder_units) AS backorder_units,
        SUM(CASE WHEN f.stockout_flag = 1 THEN 1 ELSE 0 END) AS stockout_orders,
        SUM(CASE WHEN f.on_time_delivery = 1 THEN 1 ELSE 0 END) AS otif_orders,
        ROUND(AVG(f.lead_time_days), 2) AS avg_lead_time_days,
        ROUND(SUM(f.net_revenue), 2) AS net_revenue,
        ROUND(SUM(f.gross_revenue - f.net_revenue), 2) AS lost_revenue
    FROM dim_warehouses w
    INNER JOIN fact_wholesale_orders f
        ON w.warehouse_id = f.warehouse_id
    GROUP BY w.warehouse_id, w.warehouse_name, w.region
)
SELECT
    warehouse_id,
    warehouse_name,
    region,
    total_orders,
    ROUND(100.0 * units_shipped / units_ordered, 2) AS fill_rate_pct,
    stockout_orders,
    ROUND(100.0 * stockout_orders / total_orders, 2) AS stockout_rate_pct,
    ROUND(100.0 * otif_orders / total_orders, 2) AS otif_rate_pct,
    avg_lead_time_days,
    net_revenue,
    lost_revenue,
    ROUND(100.0 * lost_revenue / SUM(lost_revenue) OVER (), 2) AS lost_revenue_share_pct
FROM wh_agg
ORDER BY lost_revenue DESC;


-- ----------------------------------------------------------------------------
-- 2. SKU ABC/Pareto Revenue Classification & Stockout Loss Ranking
-- ----------------------------------------------------------------------------
WITH sku_agg AS (
    SELECT
        p.sku_id,
        p.sku_name,
        p.category,
        COUNT(*) AS total_orders,
        SUM(CASE WHEN f.stockout_flag = 1 THEN 1 ELSE 0 END) AS stockout_orders,
        SUM(f.backorder_units) AS backorder_units,
        ROUND(SUM(f.net_revenue), 2) AS net_revenue,
        ROUND(SUM(f.gross_revenue - f.net_revenue), 2) AS lost_revenue
    FROM dim_products p
    INNER JOIN fact_wholesale_orders f
        ON p.sku_id = f.sku_id
    GROUP BY p.sku_id, p.sku_name, p.category
),
sku_pareto AS (
    SELECT
        *,
        ROUND(100.0 * stockout_orders / total_orders, 2) AS stockout_rate_pct,
        ROUND(
            100.0 * SUM(net_revenue) OVER (
                ORDER BY net_revenue DESC, sku_id ASC
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            ) / SUM(net_revenue) OVER (),
            2
        ) AS cumulative_rev_pct,
        RANK() OVER (ORDER BY lost_revenue DESC, sku_id ASC) AS lost_revenue_rank
    FROM sku_agg
)
SELECT
    sku_id,
    sku_name,
    category,
    total_orders,
    stockout_orders,
    stockout_rate_pct,
    backorder_units,
    net_revenue,
    lost_revenue,
    cumulative_rev_pct,
    CASE
        WHEN cumulative_rev_pct <= 80.0 THEN 'A'
        WHEN cumulative_rev_pct <= 95.0 THEN 'B'
        ELSE 'C'
    END AS abc_class,
    lost_revenue_rank
FROM sku_pareto
ORDER BY lost_revenue_rank ASC;


-- ----------------------------------------------------------------------------
-- 3. Product Category Stockout & Revenue Impact
-- ----------------------------------------------------------------------------
SELECT
    p.category,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN f.stockout_flag = 1 THEN 1 ELSE 0 END) AS stockout_orders,
    ROUND(100.0 * SUM(CASE WHEN f.stockout_flag = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS stockout_rate_pct,
    ROUND(SUM(f.net_revenue), 2) AS net_revenue,
    ROUND(SUM(f.gross_revenue - f.net_revenue), 2) AS lost_revenue,
    ROUND(100.0 * SUM(f.gross_revenue - f.net_revenue) / SUM(SUM(f.gross_revenue - f.net_revenue)) OVER (), 2) AS lost_revenue_share_pct
FROM dim_products p
INNER JOIN fact_wholesale_orders f
    ON p.sku_id = f.sku_id
GROUP BY p.category
ORDER BY lost_revenue DESC;
