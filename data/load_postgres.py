import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("postgresql+psycopg2://admin:admin@localhost:5433/olist")

tables = {
    "orders":      "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "sellers":     "olist_sellers_dataset.csv",
}

for table, file in tables.items():
    df = pd.read_csv(f"data/{file}")
    df.to_sql(table, engine, if_exists="replace", index=False)
    print(f"✅ Loaded {len(df)} rows into {table}")

print("All tables loaded successfully!")