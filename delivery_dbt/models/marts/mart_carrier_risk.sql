WITH carrier_metrics AS (
    SELECT
        seller_id,
        total_orders,
        delayed_orders,
        sla_breaches,
        avg_price,
        delay_frequency,
        sla_breach_rate,
        drsi_score,
        rtdci_cost,
        computed_at
    FROM carrier_metrics
),

risk_categories AS (
    SELECT
        *,
        CASE
            WHEN drsi_score >= 30 THEN 'High Risk'
            WHEN drsi_score >= 15 THEN 'Medium Risk'
            ELSE 'Low Risk'
        END AS risk_category
    FROM carrier_metrics
)

SELECT * FROM risk_categories
ORDER BY drsi_score DESC