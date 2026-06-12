import json
import boto3
import pyarrow as pa
import pyarrow.parquet as pq
import pandas as pd
from confluent_kafka import Consumer, KafkaError
from datetime import datetime
import io

# MinIO connection (your local S3)
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin"
)

# Create bucket if it doesn't exist
try:
    s3.create_bucket(Bucket="processed")
    print("Created bucket: processed")
except:
    print("Bucket already exists: processed")

# Kafka consumer config
consumer = Consumer({
    'bootstrap.servers': 'localhost:9092',
    'group.id': 'flink-etl-group',
    'auto.offset.reset': 'earliest'
})

consumer.subscribe(['shipment_events'])
print("Listening to Kafka topic: shipment_events...")

buffer = []
batch_size = 100

def detect_anomaly(event):
    anomaly = False
    reason = "none"
    
    if event["status"] not in ["delivered", "shipped"]:
        anomaly = True
        reason = f"unexpected_status:{event['status']}"
    
    if event["actual_delivery"] == "NaT" or event["actual_delivery"] == "None":
        anomaly = True
        reason = "missing_delivery_date"
    
    if event["price"] <= 0:
        anomaly = True
        reason = "invalid_price"
    
    return anomaly, reason

def write_to_minio(records):
    df = pd.DataFrame(records)
    table = pa.Table.from_pandas(df)
    buffer = io.BytesIO()
    pq.write_table(table, buffer)
    buffer.seek(0)
    filename = f"shipments_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.parquet"
    s3.put_object(
        Bucket="processed",
        Key=filename,
        Body=buffer.getvalue()
    )
    print(f"Written {len(records)} records to MinIO: {filename}")

try:
    while True:
        msg = consumer.poll(1.0)
        
        if msg is None:
            if buffer:
                write_to_minio(buffer)
                buffer = []
            continue
            
        if msg.error():
            if msg.error().code() == KafkaError._PARTITION_EOF:
                continue
            else:
                print(f"Error: {msg.error()}")
                break
        
        event = json.loads(msg.value().decode("utf-8"))
        anomaly, reason = detect_anomaly(event)
        event["anomaly_flag"] = anomaly
        event["anomaly_reason"] = reason
        event["processed_ts"] = datetime.utcnow().isoformat()
        
        buffer.append(event)
        print(f"Processed: {event['order_id']} | anomaly: {anomaly} | reason: {reason}")
        
        if len(buffer) >= batch_size:
            write_to_minio(buffer)
            buffer = []

except KeyboardInterrupt:
    print("Stopping consumer...")
finally:
    consumer.close()