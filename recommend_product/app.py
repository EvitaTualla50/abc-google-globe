
from flask import Flask, request, jsonify
import os
import re
from google import generativeai as genai

app = Flask(__name__)

# Configure Gemini
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

PRODUCT_KEYWORDS = {
    "Inquiro Audience Builder": [
        "segment","audience","targeting","campaign","personalization",
        "customer group","segmentation"
    ],
    "Inquiro Acquisition Suite": [
        "acquisition","leads","signup","conversion","remarketing","funnel"
    ],
    "Inquiro Footfall Analysis": [
        "foot traffic","mall","store visit","physical location","geo","movement"
    ],
    "Inquiro Credibility Score": [
        "risk","credit","underwriting","fraud","validation","score"
    ],
    "Data Analytics as a Service": [
        "reporting","dashboard","analytics","insights","kpi","data modeling"
    ],
    "Snowflake": [
        "warehouse","lakehouse","etl","storage","compute","pipeline"
    ]
}

def extract_keywords(text):
    if not text:
        return []
    text = text.lower()
    return re.findall(r"[a-zA-Z]+", text)

@app.route("/recommend_product", methods=["POST"])
def recommend_product():
    data = request.get_json() or {}

    pain = data.get("pain_point", "")
    objective = data.get("objective", "")
    possible_solution = data.get("possible_solution", "")

    full_text = f"{pain} {objective} {possible_solution}"

    # Step 1: Ask Gemini to summarize intent
    model = genai.GenerativeModel("gemini-1.5-flash")
    prompt = f"Summarize the business problem: {full_text}"
    try:
        ai_summary = model.generate_content(prompt).text
    except Exception:
        ai_summary = full_text  # fallback

    tokens = extract_keywords(ai_summary)

    match_scores = {}
    for product, keywords in PRODUCT_KEYWORDS.items():
        score = sum(1 for k in keywords if k in ai_summary.lower())
        if score > 0:
            match_scores[product] = score

    if not match_scores:
        return jsonify({
            "recommended_product": None,
            "match_reason": "No product matched the provided pain point or objective.",
            "priority": "Low"
        })

    best_product = max(match_scores, key=match_scores.get)
    score = match_scores[best_product]

    priority = "High" if score >= 2 else "Medium"

    return jsonify({
        "recommended_product": best_product,
        "match_reason": f"Matched based on keywords found in text. Gemini summary: {ai_summary}",
        "priority": priority
    })
