
from flask import Flask, request, jsonify
from google.cloud import bigquery
import os
from datetime import datetime

app = Flask(__name__)

PROJECT = os.environ.get("GCP_PROJECT", "stellar-builder-404806")
DATASET = os.environ.get("BQ_DATASET", "agent_data")
TABLE = "product_catalog"

bq = bigquery.Client(project=PROJECT)

# -----------------------------
# Product Catalog Data
# -----------------------------
PRODUCTS = [
    {
        "product_name": "Inquiro Audience Builder",
        "inclusions": "Audience segmentation module, lookalike modeling, persona clustering",
        "base_otc": 50000,
        "base_mrc": 150000,
        "description": "Powerful audience segmentation and persona creation.",
        "default_contract_months": 12,
        "pricing_rules": "Base MRC includes up to 5M profiles; excess billed per CPM.",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "product_name": "Inquiro Acquisition Suite",
        "inclusions": "Lead scoring, acquisition analytics, conversion funnel tracking",
        "base_otc": 80000,
        "base_mrc": 250000,
        "description": "End-to-end acquisition optimization.",
        "default_contract_months": 12,
        "pricing_rules": "Includes up to 100K monthly events; additional usage billed.",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "product_name": "Inquiro Footfall Analysis",
        "inclusions": "Store visit insights, heatmaps, mobility segmentation",
        "base_otc": 60000,
        "base_mrc": 200000,
        "description": "Mall and store foot traffic measurement.",
        "default_contract_months": 12,
        "pricing_rules": "Covers up to 10 store locations; additional billed per site.",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "product_name": "Inquiro Credibility Score",
        "inclusions": "Risk scoring API, identity validation, fraud checks",
        "base_otc": 50000,
        "base_mrc": 120000,
        "description": "Risk and identity validation scoring.",
        "default_contract_months": 12,
        "pricing_rules": "Includes 50K API calls/month; overage billed per call.",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "product_name": "Data Analytics as a Service",
        "inclusions": "Dashboarding, reporting, custom analytics support",
        "base_otc": 40000,
        "base_mrc": 100000,
        "description": "End-to-end data analytics support.",
        "default_contract_months": 6,
        "pricing_rules": "Includes up to 5 dashboards and 20 data sources.",
        "created_at": datetime.utcnow().isoformat()
    },
    {
        "product_name": "Snowflake",
        "inclusions": "Data warehouse setup, compute provisioning, storage",
        "base_otc": 30000,
        "base_mrc": 80000,
        "description": "Cloud data warehousing and compute.",
        "default_contract_months": 12,
        "pricing_rules": "Usage-based billing based on credits consumed.",
        "created_at": datetime.utcnow().isoformat()
    }
]

@app.route("/init_product_catalog", methods=["POST"])
def init_product_catalog():

    table_id = f"{PROJECT}.{DATASET}.{TABLE}"

    # Insert each product row
    errors = bq.insert_rows_json(table_id, PRODUCTS)

    if errors:
        return jsonify({"error": errors}), 500

    return jsonify({
        "message": "Product catalog initialized",
        "processed": [p["product_name"] for p in PRODUCTS]
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
