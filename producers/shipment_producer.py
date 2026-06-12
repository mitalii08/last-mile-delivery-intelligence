import json
import time
import pandas as pd
from confluent_kafka import Producer
from sqlalchemy import create_engine
from datetime import datetime

engine = create_engine("postgresql+psycopg2://admin:admin@localhost:5433/olist")

producer = Producer({
    'bootstrap.servers': 'localhost:9092'
})


print("Loading orders from PostgreSQL...")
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
    LIMIT 10000
"""

df = pd.read_sql(query, engine)
print(f"Loaded {len(df)} records. Starting to stream into Kafka...")

for _, row in df.iterrows():
    event = {
        "order_id":           row["order_id"],
        "seller_id":          row["seller_id"],
        "status":             row["order_status"],
        "price":              float(row["price"]),
        "purchase_ts":        str(row["order_purchase_timestamp"]),
        "estimated_delivery": str(row["order_estimated_delivery_date"]),
        "actual_delivery":    str(row["order_delivered_customer_date"]),
        "event_ts":           datetime.utcnow().isoformat()
    }
    producer.produce(
        "shipment_events",
        value=json.dumps(event).encode("utf-8")
    )
    producer.poll(0)
    print(f"Sent: {event['order_id']} | status: {event['status']} | price: ${event['price']}")
    time.sleep(0.05)

producer.flush()
print("All events streamed successfully!")