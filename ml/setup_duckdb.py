import duckdb

conn = duckdb.connect("delivery_intelligence.duckdb")

conn.execute("""
    CREATE TABLE IF NOT EXISTS shipment_events (
        order_id VARCHAR,
        seller_id VARCHAR,
        status VARCHAR,
        price DOUBLE,
        purchase_ts VARCHAR,
        estimated_delivery VARCHAR,
        actual_delivery VARCHAR,
        event_ts VARCHAR,
        anomaly_flag BOOLEAN,
        anomaly_reason VARCHAR,
        processed_ts VARCHAR
    )
""")

conn.execute("""
    CREATE TABLE IF NOT EXISTS carrier_metrics (
        seller_id VARCHAR,
        total_orders INTEGER,
        delayed_orders INTEGER,
        sla_breaches INTEGER,
        avg_price DOUBLE,
        delay_frequency DOUBLE,
        sla_breach_rate DOUBLE,
        drsi_score DOUBLE,
        rtdci_cost DOUBLE,
        computed_at VARCHAR
    )
""")

print("DuckDB database created successfully!")
print("Tables: shipment_events, carrier_metrics")

conn.close()