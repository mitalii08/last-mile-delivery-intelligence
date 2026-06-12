import duckdb
import requests
import json
from datetime import datetime

import os
from dotenv import load_dotenv
load_dotenv()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
DRSI_THRESHOLD = 35.0

def send_slack_alert(carrier_id, drsi_score, rtdci_cost, delay_frequency):
    message = {
        "text": f":rotating_light: *HIGH RISK CARRIER ALERT*",
        "attachments": [
            {
                "color": "#FF0000",
                "fields": [
                    {"title": "Carrier ID", "value": carrier_id[:16] + "...", "short": True},
                    {"title": "DRSI Score", "value": f"{drsi_score:.2f} / 100", "short": True},
                    {"title": "Cost Exposure (RTDCI)", "value": f"${rtdci_cost:,.2f}", "short": True},
                    {"title": "Delay Frequency", "value": f"{delay_frequency*100:.1f}%", "short": True},
                    {"title": "Threshold Breached", "value": f"DRSI > {DRSI_THRESHOLD}", "short": True},
                    {"title": "Detected At", "value": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"), "short": True},
                ],
                "footer": "Last-Mile Delivery Intelligence Platform"
            }
        ]
    }
    
    response = requests.post(
        SLACK_WEBHOOK_URL,
        data=json.dumps(message),
        headers={"Content-Type": "application/json"}
    )
    return response.status_code

print("Connecting to DuckDB...")
conn = duckdb.connect("delivery_intelligence.duckdb")

high_risk_carriers = conn.execute(f"""
    SELECT seller_id, drsi_score, rtdci_cost, delay_frequency
    FROM carrier_metrics
    WHERE drsi_score > {DRSI_THRESHOLD}
    ORDER BY drsi_score DESC
    LIMIT 5
""").df()

conn.close()

if len(high_risk_carriers) == 0:
    print("No high risk carriers found above threshold.")
else:
    print(f"Found {len(high_risk_carriers)} high risk carriers. Sending alerts...")
    for _, row in high_risk_carriers.iterrows():
        status = send_slack_alert(
            row["seller_id"],
            row["drsi_score"],
            row["rtdci_cost"],
            row["delay_frequency"]
        )
        if status == 200:
            print(f"✅ Alert sent for carrier {row['seller_id'][:16]}... DRSI: {row['drsi_score']:.2f}")
        else:
            print(f"❌ Failed to send alert. Status: {status}")

print("Alerting complete!")