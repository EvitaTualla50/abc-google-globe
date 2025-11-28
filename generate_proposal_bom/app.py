import os
import json
import tempfile
from flask import Flask, request, jsonify
from google.cloud import storage
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import inch

app = Flask(__name__)

BUCKET_NAME = "abc-bom-files-globe"
FOLDER = "boms"

# Load local BOM templates
def load_bom_template(product):
    file_path = f"/app/{product}.json"
    if not os.path.exists(file_path):
        return None
    with open(file_path, "r") as f:
        return json.load(f)

# Upload to GCS
def upload_file_to_gcs(local_path, dest_blob):
    client = storage.Client()
    bucket = client.bucket(BUCKET_NAME)
    blob = bucket.blob(dest_blob)
    blob.upload_from_filename(local_path)
    return f"gs://{BUCKET_NAME}/{dest_blob}"

# ---- PDF GENERATOR ----
def generate_pdf_proposal(data):
    # IMPORTANT: PDF must be written in binary mode
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf", mode="wb")
    pdf_path = tmp.name
    tmp.close()

    c = canvas.Canvas(pdf_path, pagesize=LETTER)
    width, height = LETTER

    # Header Bar
    c.setFillColorRGB(0.0, 0.40, 0.80)
    c.rect(0, height - 70, width, 70, fill=1)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, height - 45, "Proposal – Bill of Materials")

    # Client Information
    y = height - 110
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Client Information:")
    y -= 20

    c.setFont("Helvetica", 12)
    c.drawString(40, y, f"Client Name: {data['client']}")
    y -= 15

    # Product Info
    y -= 20
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Product Information:")
    y -= 20

    c.setFont("Helvetica", 12)
    c.drawString(40, y, f"Product: {data['product']}")
    y -= 15
    c.drawString(40, y, f"Contract Term (Months): {data['contract_term_months']}")
    y -= 15
    c.drawString(40, y, f"Currency: {data['currency']}")
    y -= 20

    # Pricing Table
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Pricing Summary:")
    y -= 25

    table_x = 40
    col_widths = [200, 100, 100]
    row_height = 22

    # Table Headers
    c.setFont("Helvetica-Bold", 12)
    headers = ["Description", "Unit Price", "Quantity"]
    for i, h in enumerate(headers):
        c.drawString(table_x + sum(col_widths[:i]) + 5, y, h)

    y -= 5
    c.line(table_x, y, table_x + sum(col_widths), y)
    y -= row_height

    # Table Row
    c.setFont("Helvetica", 12)
    c.drawString(table_x + 5, y + 5, data["product"])
    c.drawString(table_x + col_widths[0] + 5, y + 5, f"{data['unit_price']:,}")
    c.drawString(
        table_x + col_widths[0] + col_widths[1] + 5,
        y + 5,
        str(data["quantity"])
    )

    y -= 5
    c.line(table_x, y, table_x + sum(col_widths), y)

    # Total Cost
    y -= 40
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Total Cost:")
    y -= 25

    c.setFont("Helvetica-Bold", 16)
    c.setFillColorRGB(0, 0.4, 0.8)
    c.drawString(40, y, f"{data['total_cost']:,} {data['currency']}")
    c.setFillColor(colors.black)

    # Footer
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.grey)
    c.drawString(
        40,
        40,
        "This proposal is confidential and intended solely for the recipient. Pricing is VAT exclusive unless stated otherwise."
    )

    c.showPage()
    c.save()

    return pdf_path

# ---- MAIN ROUTE ----
@app.post("/generate_proposal_bom")
def generate_proposal_bom():
    data = request.json

    required = ["client", "product", "quantity", "contract_term", "currency"]
    for f in required:
        if f not in data:
            return jsonify({"error": f"Missing field: {f}"}), 400

    bom = load_bom_template(data["product"])
    if not bom:
        return jsonify({"error": "Unknown product"}), 400

    # FIX: Compute correct unit price
    unit_price = bom["base_price_mrc"] + bom["base_price_otc"]

    output = {
        "client": data["client"],
        "product": bom["product_name"],
        "unit_price": unit_price,
        "quantity": data["quantity"],
        "contract_term_months": data["contract_term"],
        "currency": data["currency"],
        "total_cost": unit_price * data["quantity"]
    }

    # Generate PDF
    pdf_file = generate_pdf_proposal(output)

    # Upload to GCS
    dest_blob = f"{FOLDER}/{data['client'].replace(' ', '_')}_{data['product']}.pdf"
    pdf_url = upload_file_to_gcs(pdf_file, dest_blob)

    return jsonify({
        "message": "Professional PDF proposal generated successfully",
        "gcs_pdf_path": pdf_url,
        "preview": output
    })

if __name__ == "__main__":
    print("Running inside Cloud Run container.")
