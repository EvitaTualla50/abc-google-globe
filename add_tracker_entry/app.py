
from flask import Flask, request, jsonify
from google.cloud import bigquery
import os

app = Flask(__name__)

PROJECT = os.environ.get("GCP_PROJECT", "stellar-builder-404806")
DATASET = os.environ.get("BQ_DATASET", "agent_data")
client = bigquery.Client(project=PROJECT)

@app.route("/add_tracker_entry", methods=["POST"])
def add_tracker_entry():
    data = request.get_json() or {}

    # Required
    if not data.get("client") or not data.get("account_manager"):
        return jsonify({"error": "client and account_manager required"}), 400

    # Only include provided fields
    allowed_fields = [
        "client", "account_manager", "squad", "tribe", "product",
        "sfa_id", "start_scoping", "end_scoping", "bom_status",
        "opportunity_status", "cancel_no_go_lost_reason", "complexity",
        "updates", "contract_term", "deal_mrc", "deal_total_otc", "tcv"
    ]

    row = {}
    for field in allowed_fields:
        if field in data and data[field] not in [None, ""]:
            row[field] = data[field]

    table_id = f"{PROJECT}.{DATASET}.tracker"
    errors = client.insert_rows_json(table_id, [row])

    if errors:
        return jsonify({"error": errors}), 500

    return jsonify({"inserted": True, "row": row})
