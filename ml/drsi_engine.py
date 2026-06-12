import duckdb
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime

# Connect to both databases
pg_engine = create_engine("postgresql+psycopg2://admin:admin@localhost:5433/olist")
duck_conn = duckdb.connect("delivery_intelligence.duckdb")

print("Loading data from PostgreSQL...")

# Pull all orders with delivery info
query = """
    SELECT 
        o.order_id,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_estimated_delivery_date,
        o.order_delivered_customer_date,
        i.seller_id,
        i.price
    FROM orders o
    JOIN order_items i ON o.order_id = i.order_id
"""

df = pd.read_sql(query, pg_engine)
print(f"Loaded {len(df)} records")

# Convert timestamps
df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
df["order_estimated_delivery_date"] = pd.to_datetime(df["order_estimated_delivery_date"])
df["order_delivered_customer_date"] = pd.to_datetime(df["order_delivered_customer_date"])

# Flag delayed orders (actual > estimated)
df["is_delayed"] = (
    df["order_delivered_customer_date"] > df["order_estimated_delivery_date"]
).fillna(False)

# Flag SLA breaches (not delivered at all or status is cancelled/unavailable)
df["is_sla_breach"] = df["order_status"].isin([
    "canceled", "unavailable"
])

print("Computing DRSI per carrier (seller)...")

# Group by seller
carrier_stats = df.groupby("seller_id").agg(
    total_orders=("order_id", "count"),
    delayed_orders=("is_delayed", "sum"),
    sla_breaches=("is_sla_breach", "sum"),
    avg_price=("price", "mean")
).reset_index()

# Compute rates
carrier_stats["delay_frequency"] = (
    carrier_stats["delayed_orders"] / carrier_stats["total_orders"]
).round(4)

carrier_stats["sla_breach_rate"] = (
    carrier_stats["sla_breaches"] / carrier_stats["total_orders"]
).round(4)

# Route risk = proxy using order volume (higher volume = more risk exposure)
max_orders = carrier_stats["total_orders"].max()
carrier_stats["route_risk"] = (
    carrier_stats["total_orders"] / max_orders
).round(4)

# DRSI Formula: weighted composite
# delay_frequency (40%) + sla_breach_rate (35%) + route_risk (25%)
carrier_stats["drsi_score"] = (
    (carrier_stats["delay_frequency"] * 0.40) +
    (carrier_stats["sla_breach_rate"] * 0.35) +
    (carrier_stats["route_risk"] * 0.25)
).round(4) * 100

# RTDCI: dollar cost of each DRSI spike
# avg_order_value x sla_breaches x breach_penalty_coefficient (1.5)
carrier_stats["rtdci_cost"] = (
    carrier_stats["avg_price"] *
    carrier_stats["sla_breaches"] *
    4.5
).round(2)

carrier_stats["computed_at"] = datetime.utcnow().isoformat()

# Write to DuckDB
duck_conn.execute("DELETE FROM carrier_metrics")
duck_conn.execute("""
    INSERT INTO carrier_metrics 
    SELECT 
        seller_id, total_orders, delayed_orders, sla_breaches,
        avg_price, delay_frequency, sla_breach_rate, drsi_score,
        rtdci_cost, computed_at
    FROM carrier_stats
""")

print(f"\n✅ DRSI computed for {len(carrier_stats)} carriers")
print(f"✅ Total preventable cost exposure: ${carrier_stats['rtdci_cost'].sum():,.2f}")
print(f"\nTop 10 highest risk carriers:")
print(carrier_stats.nlargest(10, "drsi_score")[
    ["seller_id", "drsi_score", "rtdci_cost", "delay_frequency", "sla_breach_rate"]
].to_string(index=False))

duck_conn.close()