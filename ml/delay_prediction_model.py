import duckdb
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import precision_score, recall_score, f1_score, classification_report
from sklearn.preprocessing import LabelEncoder
import pickle
from datetime import datetime

print("Loading data from PostgreSQL...")
pg_engine = create_engine("postgresql+psycopg2://admin:admin@localhost:5433/olist")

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

# Feature engineering
df["purchase_ts"] = pd.to_datetime(df["order_purchase_timestamp"])
df["estimated_delivery"] = pd.to_datetime(df["order_estimated_delivery_date"])
df["actual_delivery"] = pd.to_datetime(df["order_delivered_customer_date"])

# Target variable — was this order delayed?
df["is_delayed"] = (
    df["actual_delivery"] > df["estimated_delivery"]
).fillna(False).astype(int)

# Features
df["days_to_estimated"] = (
    df["estimated_delivery"] - df["purchase_ts"]
).dt.days.fillna(0)

df["purchase_dayofweek"] = df["purchase_ts"].dt.dayofweek
df["purchase_month"] = df["purchase_ts"].dt.month
df["purchase_hour"] = df["purchase_ts"].dt.hour
df["price_log"] = np.log1p(df["price"])

# Carrier tier — how many orders does this seller have
seller_order_counts = df.groupby("seller_id")["order_id"].count().reset_index()
seller_order_counts.columns = ["seller_id", "seller_order_count"]
df = df.merge(seller_order_counts, on="seller_id", how="left")

# Carrier risk from DRSI
duck_conn = duckdb.connect("delivery_intelligence.duckdb")
carrier_risk = duck_conn.execute("""
    SELECT seller_id, drsi_score, delay_frequency, sla_breach_rate 
    FROM carrier_metrics
""").df()
duck_conn.close()

df = df.merge(carrier_risk, on="seller_id", how="left")
df["drsi_score"] = df["drsi_score"].fillna(0)
df["delay_frequency"] = df["delay_frequency"].fillna(0)
df["sla_breach_rate"] = df["sla_breach_rate"].fillna(0)

# Final feature set
features = [
    "days_to_estimated",
    "purchase_dayofweek",
    "purchase_month", 
    "purchase_hour",
    "price_log",
    "seller_order_count",
    "drsi_score",
    "delay_frequency",
    "sla_breach_rate"
]

# Sort by purchase timestamp for time series split
df = df.sort_values("purchase_ts").reset_index(drop=True)
df = df.dropna(subset=features + ["is_delayed"])

X = df[features]
y = df["is_delayed"]

print(f"Training on {len(X)} records")
print(f"Delayed orders: {y.sum()} ({y.mean()*100:.1f}%)")

# Time series cross validation
tscv = TimeSeriesSplit(n_splits=5)
model = GradientBoostingClassifier(
    n_estimators=100,
    learning_rate=0.1,
    max_depth=4,
    random_state=42
)

print("\nRunning TimeSeriesSplit cross validation...")
fold_scores = []
for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    precision = precision_score(y_test, y_pred, zero_division=0)
    fold_scores.append(precision)
    print(f"Fold {fold+1} precision: {precision:.3f}")

print(f"\nAverage precision across folds: {sum(fold_scores)/len(fold_scores):.3f}")

# Train final model on all data
model.fit(X, y)
y_pred_final = model.predict(X)
print("\nFinal model performance:")
print(classification_report(y, y_pred_final))

# Save model
with open("ml/delay_model.pkl", "wb") as f:
    pickle.dump(model, f)

print("✅ Model saved to ml/delay_model.pkl")
print("✅ Delay prediction model complete!")