
from flask import Flask, request, jsonify
from google.cloud import bigquery
import os

app = Flask(__name__)
PROJECT = os.environ.get("GCP_PROJECT", "stellar-builder-404806")
DATASET = os.environ.get("BQ_DATASET", "agent_data")
client = bigquery.Client(project=PROJECT)

@app.route("/get_client_context", methods=["POST"])
def get_client_context():
    data = request.get_json() or {}
    client_name = data.get("client_name")
    if not client_name:
        return jsonify({"error":"client_name required"}), 400
    q = """
    SELECT * FROM `{project}.{dataset}.tracker`
    WHERE LOWER(client) = LOWER(@name)
    LIMIT 1
    """.format(project=PROJECT, dataset=DATASET)
    job = client.query(q, job_config=bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("name","STRING",client_name)]
    ))
    rows = [dict(r) for r in job.result()]
    if not rows:
        return jsonify({"found": False})
    return jsonify({"found": True, "client_context": rows[0]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
