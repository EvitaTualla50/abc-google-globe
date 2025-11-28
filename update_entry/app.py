
import os
from flask import Flask, request, jsonify
from google.cloud import bigquery
from datetime import datetime

app = Flask(__name__)

PROJECT = os.environ.get("GCP_PROJECT", "stellar-builder-404806")
DATASET = os.environ.get("BQ_DATASET", "agent_data")
BQ = bigquery.Client(project=PROJECT)

# Allowed fields per table (matches your schema & add_* tools)
ALLOWED_FIELDS = {
    "tracker": {
        "client","account_manager","squad","tribe","product",
        "sfa_id","start_scoping","end_scoping","bom_status",
        "opportunity_status","cancel_no_go_lost_reason","complexity",
        "updates","contract_term","deal_mrc","deal_total_otc","tcv",
        "updated_by","updated_at","entry_id"
    },
    "scoping": {
        "client","account_manager","pain_point","objective","possible_solution",
        "recommended_product","match_reason","priority","scoping_notes",
        "updated_by","updated_at","entry_id"
    }
}

def validate_entry_type(raw):
    raw = raw.lower()
    if raw in ("tracker", "scoping"):
        return raw
    if raw == "scoping_mapping":
        return "scoping"
    return None

@app.route("/update_entry", methods=["POST"])
def update_entry():
    data = request.get_json() or {}

    entry_type = validate_entry_type(data.get("entry_type"))
    if not entry_type:
        return jsonify({"error": "entry_type must be 'tracker' or 'scoping'"}), 400

    filters = data.get("filters")
    updates = data.get("updates")

    if not isinstance(filters, dict) or not filters:
        return jsonify({"error": "filters must be a non-empty dict"}), 400
    if not isinstance(updates, dict) or not updates:
        return jsonify({"error": "updates must be a non-empty dict"}), 400

    allowed = ALLOWED_FIELDS[entry_type]

    # Validate fields
    invalid_updates = [f for f in updates if f not in allowed]
    if invalid_updates:
        return jsonify({"error": f"Invalid update fields: {invalid_updates}"}), 400

    invalid_filters = [f for f in filters if f not in allowed]
    if invalid_filters:
        return jsonify({"error": f"Invalid filter fields: {invalid_filters}"}), 400

    # Auto-set updated_at
    if "updated_at" not in updates:
        updates["updated_at"] = datetime.utcnow().isoformat() + "Z"

    # Build UPDATE statement
    table = "tracker" if entry_type == "tracker" else "scoping_mapping"
    table_id = f"`{PROJECT}.{DATASET}.{table}`"

    set_clauses = []
    where_clauses = []
    params = []

    # SET clauses
    for i, (k, v) in enumerate(updates.items()):
        pname = f"u_{i}"
        set_clauses.append(f"`{k}` = @{pname}")
        params.append(bigquery.ScalarQueryParameter(pname, "STRING", str(v)))

    # WHERE clauses
    for j, (k, v) in enumerate(filters.items()):
        pname = f"f_{j}"
        where_clauses.append(f"LOWER(`{k}`) = LOWER(@{pname})")
        params.append(bigquery.ScalarQueryParameter(pname, "STRING", str(v)))

    set_sql = ", ".join(set_clauses)
    where_sql = " AND ".join(where_clauses)
    sql = f"UPDATE {table_id} SET {set_sql} WHERE {where_sql}"

    try:
        job_cfg = bigquery.QueryJobConfig(query_parameters=params)
        BQ.query(sql, job_config=job_cfg).result()
    except Exception as e:
        return jsonify({"error": "BigQuery update failed", "details": str(e)}), 500

    # Return updated rows
    sel_where = " AND ".join([f"LOWER(`{k}`)=LOWER(@{k})" for k in filters.keys()])
    sel_params = [
        bigquery.ScalarQueryParameter(k, "STRING", str(filters[k]))
        for k in filters.keys()
    ]

    select_sql = (
        f"SELECT * FROM {table_id} WHERE {sel_where} LIMIT 10"
    )
    sel_cfg = bigquery.QueryJobConfig(query_parameters=sel_params)
    rows = [dict(r) for r in BQ.query(select_sql, job_config=sel_cfg).result()]

    return jsonify({
        "message": "Update successful",
        "updated_rows": rows
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
