import duckdb
import pandas as pd

conn = duckdb.connect("delivery_intelligence.duckdb")

print("Exporting mart_carrier_risk...")
carrier_risk = conn.execute("SELECT * FROM mart_carrier_risk").df()
carrier_risk.to_csv("data/mart_carrier_risk.csv", index=False)
print(f"✅ Exported {len(carrier_risk)} rows to data/mart_carrier_risk.csv")

print("Exporting mart_cost_exposure...")
cost_exposure = conn.execute("SELECT * FROM mart_cost_exposure").df()
cost_exposure.to_csv("data/mart_cost_exposure.csv", index=False)
print(f"✅ Exported {len(cost_exposure)} rows to data/mart_cost_exposure.csv")

conn.close()
print("All exports complete!")