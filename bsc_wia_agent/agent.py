# agent.py
import os
import time
import json
import requests
import datetime
from flask import Flask, request, jsonify
from google.cloud import bigquery
import google.generativeai as genai   

# -----------------------
# Gemini Configuration
# -----------------------
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Default Gemini model (✔ must be v1 or v1beta compatible)
GEMINI_MODEL = "gemini-1.5-flash-001"

app = Flask(__name__)

# -----------------------
# Microservice Config
# -----------------------
SERVICES = {
    "add_tracker_entry": os.getenv("ADD_TRACKER_ENTRY_URL"),
    "add_scoping_entry": os.getenv("ADD_SCOPING_ENTRY_URL"),
    "recommend_product": os.getenv("RECOMMEND_PRODUCT_URL"),
    "generate_proposal_bom": os.getenv("GENERATE_PROPOSAL_BOM_URL"),
    "update_entry": os.getenv("UPDATE_ENTRY_URL"),
    "get_client_context": os.getenv("GET_CLIENT_CONTEXT_URL"),
    "get_dashboard_data": os.getenv("GET_DASHBOARD_DATA_URL"),
    "init_product_catalog": os.getenv("INIT_PRODUCT_CATALOG_URL")
}

ROUTES = {
    "add_tracker_entry": "/add_tracker_entry",
    "add_scoping_entry": "/add_scoping_entry",
    "recommend_product": "/recommend_product",
    "generate_proposal_bom": "/generate_proposal_bom",
    "update_entry": "/update_entry",
    "get_client_context": "/get_client_context",
    "get_dashboard_data": "/get_dashboard_data",
    "init_product_catalog": "/init_product_catalog"
}

# -----------------------
# BigQuery Logging Config
# -----------------------
BQ_PROJECT = os.environ.get("GCP_PROJECT") or os.environ.get("GOOGLE_CLOUD_PROJECT")
BQ_DATASET = os.environ.get("BQ_DATASET", "agent_data")
BQ_TABLE = os.environ.get("BQ_TABLE", "agent_events")

bq_client = None
if BQ_PROJECT:
    try:
        bq_client = bigquery.Client(project=BQ_PROJECT)
    except Exception:
        bq_client = None


# -----------------------
# Utility Helpers
# -----------------------
def get_identity_token(audience: str):
    """Fetch Cloud Run identity token (works inside Cloud Run only)."""
    try:
        url = (
            "http://metadata/computeMetadata/v1/instance/service-accounts/default/identity"
            f"?audience={audience}"
        )
        r = requests.get(url, headers={"Metadata-Flavor": "Google"}, timeout=2)
        return r.text
    except Exception:
        return None


def call_service(tool_name: str, payload: dict):
    """Unified microservice caller with observability metadata."""
    base = SERVICES.get(tool_name)
    route = ROUTES.get(tool_name, "")
    if not base:
        return {"error": f"Service URL for {tool_name} not configured."}

    url = base.rstrip("/") + route

    # Identity token for Cloud Run
    token = os.environ.get("AUTH_TOKEN") or get_identity_token(url)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        start = time.time()
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        latency = round(time.time() - start, 3)

        try:
            body = resp.json()
        except:
            body = {"raw_text": resp.text}

        return {
            "tool": tool_name,
            "url": url,
            "status_code": resp.status_code,
            "latency_seconds": latency,
            "response": body
        }
    except Exception as e:
        return {"tool": tool_name, "error": str(e)}


# -----------------------
# BigQuery Observability
# -----------------------
def log_event_to_bq(event: dict):
    if not bq_client:
        return False

    try:
        table_id = f"{BQ_PROJECT}.{BQ_DATASET}.{BQ_TABLE}"
        row = {
            "event_ts": datetime.datetime.utcnow().isoformat(),
            "user_query": event.get("user_query"),
            "plan": json.dumps(event.get("plan"))[:3000],
            "tools": json.dumps(event.get("tools"))[:3000],
            "result_summary": json.dumps(event.get("result_summary"))[:3000],
            "status": event.get("status", "unknown")
        }
        bq_client.insert_rows_json(table_id, [row])
        return True
    except Exception as e:
        print("BQ logging failed:", str(e))
        return False


# -----------------------
# Gemini Planner
# -----------------------
def plan_with_gemini(user_query: str):
    """Natural-language → structured workflow plan."""

    if not GEMINI_API_KEY:
        # Fallback simple rule-based plan
        lower = user_query.lower()

        if "proposal" in lower:
            client = "ACME Corp"
            return [
                {"tool": "get_client_context", "payload": {"client_name": client}},
                {"tool": "recommend_product", "payload": {}},
                {
                    "tool": "generate_proposal_bom",
                    "payload": {
                        "client": client,
                        "product": "inquiro_acquisition_suite",
                        "quantity": 1,
                        "contract_term": 12,
                        "currency": "PHP"
                    }
                }
            ]

        return [{"tool": "get_client_context", "payload": {"client_name": ""}}]

    # ---------- Gemini LLM Call ----------
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)

        prompt = f"""
        You are a workflow orchestration planner.

        Convert the user instruction into a JSON array.
        Each item must contain:
            - "tool"
            - "payload"

        Allowed tools:
        {list(ROUTES.keys())}

        Return ONLY JSON. No explanation.

        User instruction:
        {user_query}
        """

        resp = model.generate_content(prompt)
        text = resp.text

        # Extract JSON array
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0 and end > start:
            plan = json.loads(text[start:end])
            # cleanup
            return [
                {"tool": step["tool"], "payload": step.get("payload", {})}
                for step in plan if "tool" in step
            ]
    except Exception as e:
        print("Gemini planning failed:", e)

    # Fallback if Gemini fails
    return [{"tool": "get_client_context", "payload": {"client_name": ""}}]


# -----------------------
# Workflow Executor
# -----------------------
def run_workflow(plan_steps, user_query=None):
    results = []
    status = "ok"

    for step in plan_steps:
        res = call_service(step["tool"], step.get("payload", {}))
        results.append(res)

        if res.get("status_code", 200) >= 400:
            status = "failed"
            break

    summary = {
        "user_query": user_query,
        "plan": plan_steps,
        "tools": [s["tool"] for s in plan_steps],
        "results": results,
        "status": status
    }

    log_event_to_bq(summary)
    return summary


# -----------------------
# API Routes
# -----------------------
@app.post("/run")
def run_agent():
    data = request.get_json(silent=True) or {}

    if "tool" in data:
        res = call_service(data["tool"], data.get("payload", {}))
        return jsonify({"mode": "direct", "tool": data["tool"], "result": res})

    if "query" in data:
        plan = plan_with_gemini(data["query"])
        summary = run_workflow(plan, data["query"])
        return jsonify({"mode": "nl", "summary": summary})

    return jsonify({"error": "Provide either 'tool' or 'query'"}), 400


@app.get("/")
def health():
    return jsonify({
        "status": "running",
        "configured_services": {k: bool(v) for k, v in SERVICES.items()}
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
