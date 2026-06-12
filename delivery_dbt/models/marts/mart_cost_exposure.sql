WITH cost_summary AS (
    SELECT
        risk_category,
        COUNT(seller_id) AS total_carriers,
        SUM(total_orders) AS total_orders,
        SUM(sla_breaches) AS total_sla_breaches,
        ROUND(SUM(rtdci_cost), 2) AS total_cost_exposure,
        ROUND(AVG(drsi_score), 2) AS avg_drsi_score
    FROM {{ ref('mart_carrier_risk') }}
    GROUP BY risk_category
)

SELECT * FROM cost_summary
ORDER BY total_cost_exposure DESC