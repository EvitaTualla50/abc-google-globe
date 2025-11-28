
from flask import Flask, request, jsonify
from google.cloud import bigquery
import os

app = Flask(__name__)

PROJECT = os.environ.get("GCP_PROJECT", "stellar-builder-404806")
DATASET = os.environ.get("BQ_DATASET", "agent_data")

bq = bigquery.Client(project=PROJECT)


# -----------------------------
# Helper: run query and return rows
# -----------------------------
def fetch(query):
    job = bq.query(query)
    return [dict(r) for r in job.result()]


@app.route("/get_dashboard_data", methods=["POST"])
def get_dashboard_data():
    try:
        # ---------------------------
        # 1. OVERVIEW SUMMARY
        # ---------------------------
        overview_q = f"""
        SELECT 
            COUNT(*) AS total_opportunities,
            SUM(tcv) AS total_tcv,
            AVG(deal_mrc) AS avg_mrc,
            AVG(deal_total_otc) AS avg_otc
        FROM `{PROJECT}.{DATASET}.tracker`
        """
        overview = fetch(overview_q)[0]

        # ---------------------------
        # 2. TRACKER BREAKDOWN
        # ---------------------------
        status_q = f"""
        SELECT opportunity_status AS status, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.tracker`
        GROUP BY status
        ORDER BY count DESC
        """
        status_breakdown = fetch(status_q)

        complexity_q = f"""
        SELECT complexity, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.tracker`
        GROUP BY complexity
        ORDER BY count DESC
        """
        complexity_breakdown = fetch(complexity_q)

        product_interest_q = f"""
        SELECT product, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.tracker`
        GROUP BY product
        ORDER BY count DESC
        """
        product_interest = fetch(product_interest_q)

        squad_q = f"""
        SELECT squad, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.tracker`
        GROUP BY squad
        ORDER BY count DESC
        """
        squad_dist = fetch(squad_q)

        tribe_q = f"""
        SELECT tribe, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.tracker`
        GROUP BY tribe
        ORDER BY count DESC
        """
        tribe_dist = fetch(tribe_q)

        # ---------------------------
        # 3. SCOPING MAP INSIGHTS
        # ---------------------------
        scoping_pain_q = f"""
        SELECT pain_point, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.scoping_mapping`
        GROUP BY pain_point
        ORDER BY count DESC
        """
        pain_points = fetch(scoping_pain_q)

        rec_prod_q = f"""
        SELECT recommended_product, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.scoping_mapping`
        GROUP BY recommended_product
        ORDER BY count DESC
        """
        recommended_products = fetch(rec_prod_q)

        priority_q = f"""
        SELECT priority, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.scoping_mapping`
        GROUP BY priority
        ORDER BY count DESC
        """
        priorities = fetch(priority_q)

        objectives_q = f"""
        SELECT objective, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.scoping_mapping`
        GROUP BY objective
        ORDER BY count DESC
        """
        objectives = fetch(objectives_q)

        solutions_q = f"""
        SELECT possible_solution, COUNT(*) AS count
        FROM `{PROJECT}.{DATASET}.scoping_mapping`
        GROUP BY possible_solution
        ORDER BY count DESC
        """
        possible_solutions = fetch(solutions_q)

        # ---------------------------
        # RETURN RESPONSE
        # ---------------------------
        return jsonify({
            "overview": overview,
            "tracker_breakdown": {
                "status": status_breakdown,
                "complexity": complexity_breakdown,
                "product_interest": product_interest,
                "squad": squad_dist,
                "tribe": tribe_dist
            },
            "scoping_insights": {
                "pain_points": pain_points,
                "recommended_products": recommended_products,
                "priority": priorities,
                "objectives": objectives,
                "possible_solutions": possible_solutions
            }
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
