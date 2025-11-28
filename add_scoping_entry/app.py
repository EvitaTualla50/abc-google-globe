
from flask import Flask, request, jsonify
from google.cloud import bigquery
import os

app = Flask(__name__)

PROJECT = os.environ.get("GCP_PROJECT", "stellar-builder-404806")
DATASET = os.environ.get("BQ_DATASET", "agent_data")
TABLE = "scoping_mapping"

bq = bigquery.Client(project=PROJECT)

# Allowed fields based on your BigQuery schema
ALLOWED_FIELDS = [
    "client",
    "account_manager",
    "pain_point",
    "objective",
    "possible_solution",
    "recommended_product",
    "match_reason",
    "priority",
    "scoping_notes"
]

@app.route("/add_scoping_entry", methods=["POST"])
def add_scoping_entry():
    data = request.get_json() or {}

    # Required fields
    if not data.get("client") or not data.get("account_manager") or not data.get("pain_point"):
        return jsonify({
            "error": "client, account_manager, and pain_point are required fields."
        }), 400

    # Filter only allowed fields
    row = {f: data[f] for f in ALLOWED_FIELDS if f in data and data[f] not in ["", None]}

    table_id = f"{PROJECT}.{DATASET}.{TABLE}"

    # Insert to BigQuery
    errors = bq.insert_rows_json(table_id, [row])

    if errors:
        return jsonify({"error": errors}), 500

    return jsonify({"inserted": True, "row": row})
