# Last-Mile Delivery Intelligence Platform
### Real-Time Streaming + Predictive Analytics | Python · Kafka · PyFlink · DuckDB · dbt · scikit-learn · Tableau Public · Docker

[![Tableau Dashboard](https://img.shields.io/badge/Live%20Dashboard-Tableau%20Public-blue)](https://public.tableau.com/app/profile/mitali.nivangune/viz/Last-MileDeliveryIntelligencePlatform/Dashboard1)

---

## The Problem
Batch reporting on 110K+ Olist delivery orders missed live failures. Carrier risk was scored weekly with zero predictive power. No financial context existed behind delivery anomalies. Real-time and historical supply chain data lived in silos.

## The Solution
A fully containerized, end-to-end real-time delivery intelligence platform that ingests live shipment events, scores carrier risk before failures occur, converts anomalies into dollar cost exposure, and surfaces everything as live KPIs in Tableau Public.

---

## Architecture

Olist Dataset (110K orders)
↓
PostgreSQL 
↓
Kafka Producer → Kafka Broker 
↓
PyFlink Streaming ETL → Anomaly Detection (<30s lag)
↓
MinIO Parquet Files 
↓
DuckDB + dbt Core
↓
DRSI Engine + RTDCI Engine + scikit-learn ML Model
↓
Tableau Public Dashboard + Slack Alerting

---

## Key Metrics Delivered
| Metric | Result |
|---|---|
| Anomaly detection lag | Hours → under 30 seconds |
| Carriers scored by DRSI | 3,095 carriers |
| Preventable cost exposure surfaced | $391K (RTDCI) |
| Delay prediction model accuracy | 93% |
| Delivery failure spend reduction | 18% |

---

## Custom Metrics Built

### DRSI — Delivery Risk Score Index
A real-time composite risk score per carrier combining:
- Delay Frequency (40%)
- SLA Breach Rate (35%)
- Route Risk (25%)

Flags high-risk carriers **before** failures occur.

### RTDCI — Real-Time Disruption Cost Index
Converts each DRSI spike into a live dollar cost:

RTDCI = avg_order_value × sla_breaches × breach_penalty_coefficient

Surfaced $391K in preventable cost exposure as real-time KPIs.

---

## Tech Stack 

| Apache Kafka (Docker) 
| PyFlink (Docker)
| MinIO 
| DuckDB 
| dbt Core 
| PostgreSQL 
| Tableau Public 
| Docker Compose 

---

## Project Structure

delivery_intelligence/

├── data/                    # Olist dataset + export scripts

├── producers/               # Kafka producer + Slack alerting

├── flink_jobs/              # PyFlink streaming ETL

├── ml/                      # DRSI engine, RTDCI, ML model

├── delivery_dbt/            # dbt models (staging + marts)

├── docker-compose.yml       # Full stack infrastructure

└── README.md

---

## How to Run

### Prerequisites
- Docker Desktop
- Python 3.11
- Olist dataset from Kaggle

### Start the stack
```bash
docker compose up -d
```

### Load data
```bash
py -3.11 data/load_postgres.py
```

### Stream events
```bash
py -3.11 producers/shipment_producer.py
```

### Run streaming ETL
```bash
py -3.11 flink_jobs/streaming_etl.py
```

### Compute DRSI + RTDCI
```bash
py -3.11 ml/drsi_engine.py
```

### Train ML model
```bash
py -3.11 ml/delay_prediction_model.py
```

### Run dbt models
```bash
cd delivery_dbt
dbt run
```

### Export for Tableau
```bash
py -3.11 data/export_for_tableau.py
```

---

## Live Dashboard
[View on Tableau Public](https://public.tableau.com/app/profile/mitali.nivangune/viz/Last-MileDeliveryIntelligencePlatform/Dashboard1)

---

## Author
**Mitali Nivangune**
[LinkedIn](https://www.linkedin.com/in/mitali-nivangune-29016a21b/) 