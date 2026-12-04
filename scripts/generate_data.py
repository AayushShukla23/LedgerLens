# scripts/generate_data.py — SECTION A: Setup, Vendors, and Car Budgets
import os
import csv
import random
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

random.seed(42)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
INVOICE_DIR = os.path.join(DATA_DIR, "invoices")
os.makedirs(INVOICE_DIR, exist_ok=True)

BUYER_NAME = "SpinHub Auto Refurbishment Pvt Ltd (SYNTHETIC)"
BUYER_STATE_CODE = "06"  # Haryana
BUYER_GSTIN = "06AABCS1429B1Z1"

# 12 Synthetic Vendors across 4 states (06=HR, 07=DL, 09=UP, 27=MH)
VENDORS = [
    {"vendor_id": "V001", "name": "Shree Shyam Auto Paints", "category": "Paint", "hsn_sac": "3208", "state": "Haryana", "state_code": "06", "gstin": "06AAACS1234A1Z5", "bank_account": "50200011223344", "ifsc": "HDFC0000123", "item_desc": "PU Automotive Base Coat Paint (Litre)", "base_price": 850.0},
    {"vendor_id": "V002", "name": "National Coat & Primers", "category": "Paint", "hsn_sac": "3208", "state": "Delhi", "state_code": "07", "gstin": "07AABCN2345B1Z6", "bank_account": "91802003344556", "ifsc": "UTIB0000456", "item_desc": "2K Clear Coat & Hardener Kit", "base_price": 1200.0},
    {"vendor_id": "V003", "name": "Gurugram Tyre House", "category": "Tyres", "hsn_sac": "4011", "state": "Haryana", "state_code": "06", "gstin": "06AAACG3456C1Z7", "bank_account": "30998877665544", "ifsc": "SBIN0001234", "item_desc": "Tubeless Radial Tyre 185/65 R15", "base_price": 4200.0},
    {"vendor_id": "V004", "name": "Apex Wheels & Treads", "category": "Tyres", "hsn_sac": "4011", "state": "Uttar Pradesh", "state_code": "09", "gstin": "09AAACA4567D1Z8", "bank_account": "00112233445566", "ifsc": "ICIC0000789", "item_desc": "All-Season Radial Tyre 175/70 R14", "base_price": 3600.0},
    {"vendor_id": "V005", "name": "Metro Spare Parts Co", "category": "Spare Parts", "hsn_sac": "8708", "state": "Delhi", "state_code": "07", "gstin": "07AABCM5678E1Z9", "bank_account": "11223344556677", "ifsc": "KKBK0000321", "item_desc": "Front Brake Pad & Rotor Assembly", "base_price": 2400.0},
    {"vendor_id": "V006", "name": "Haryana OEM Spares", "category": "Spare Parts", "hsn_sac": "8708", "state": "Haryana", "state_code": "06", "gstin": "06AAACH6789F1Z1", "bank_account": "22334455667788", "ifsc": "HDFC0000654", "item_desc": "Clutch Plate & Pressure Cover Set", "base_price": 3800.0},
    {"vendor_id": "V007", "name": "Noida Auto Electricals", "category": "Spare Parts", "hsn_sac": "8512", "state": "Uttar Pradesh", "state_code": "09", "gstin": "09AAACN7890G1Z2", "bank_account": "33445566778899", "ifsc": "ICIC0000987", "item_desc": "Headlamp Assembly & Wiring Harness", "base_price": 2950.0},
    {"vendor_id": "V008", "name": "Western Bearings & Filters", "category": "Spare Parts", "hsn_sac": "8482", "state": "Maharashtra", "state_code": "27", "gstin": "27AAACW8901H1Z3", "bank_account": "44556677889900", "ifsc": "SBIN0004321", "item_desc": "Engine Oil, Air & Cabin Filter Service Kit", "base_price": 1450.0},
    {"vendor_id": "V009", "name": "ShinePro Car Detailing", "category": "Detailing", "hsn_sac": "998714", "state": "Haryana", "state_code": "06", "gstin": "06AAACS9012J1Z4", "bank_account": "55667788990011", "ifsc": "HDFC0000999", "item_desc": "Full Interior Dry-Clean & 3-Step Rubbing Polish", "base_price": 2200.0},
    {"vendor_id": "V010", "name": "GlossCraft Studio LLP", "category": "Detailing", "hsn_sac": "998714", "state": "Delhi", "state_code": "07", "gstin": "07AAACG0123K1Z5", "bank_account": "66778899001122", "ifsc": "UTIB0000888", "item_desc": "Engine Bay Degreasing & Ceramic Coating", "base_price": 3100.0},
    {"vendor_id": "V011", "name": "VahanQuick RC Consultants", "category": "RC Transfer", "hsn_sac": "998311", "state": "Haryana", "state_code": "06", "gstin": "06AAACV1122L1Z6", "bank_account": "77889900112233", "ifsc": "ICIC0000555", "item_desc": "RTO Ownership Transfer & Hypothecation Removal", "base_price": 1800.0},
    {"vendor_id": "V012", "name": "NCR Legal & RTO Services", "category": "RC Transfer", "hsn_sac": "998311", "state": "Uttar Pradesh", "state_code": "09", "gstin": "09AAACN2233M1Z7", "bank_account": "88990011223344", "ifsc": "SBIN0007777", "item_desc": "Inter-State NOC & RC Smart Card Processing", "base_price": 2100.0},
]

def write_csv(filename, fieldnames, rows):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows):>3} rows -> data/{filename}")

# Generate 40 Indian Car Registration Numbers with Refurb Budgets
rto_prefixes = ["HR26", "HR51", "DL01", "DL08", "UP16", "UP14"]
series_letters = ["AB", "CD", "EF", "GH", "JK", "MN"]
CAR_BUDGETS = []
for i in range(1, 41):
    prefix = rto_prefixes[(i - 1) % len(rto_prefixes)]
    series = series_letters[(i - 1) % len(series_letters)]
    reg_no = f"{prefix}{series}{1000 + i * 37}"
    # Most cars get Rs 65,000 - 90,000 budget; Car #0 (HR26AB1037) gets a tight Rs 25,000 budget for testing OVER_CAR_BUDGET
    budget = 25000.0 if i == 1 else float(random.choice([65000, 75000, 85000, 95000]))
    CAR_BUDGETS.append({
        "car_reg_no": reg_no,
        "model_variant": random.choice(["Maruti Swift VXi", "Hyundai i20 Sportz", "Honda City VX", "Tata Nexon XZ+", "Kia Seltos HTK"]),
        "refurb_budget_inr": budget
    })
    
# scripts/generate_data.py — SECTION B: 150 POs and 150 Goods Receipts
BASE_DATE = datetime(2026, 9, 1)
PURCHASE_ORDERS = []
GOODS_RECEIPTS = []

for po_idx in range(1, 151):
    po_number = f"PO-{2026000 + po_idx}"
    gr_number = f"GR-{5000 + po_idx}"
    vendor = VENDORS[(po_idx - 1) % len(VENDORS)]
    # Reserve CAR_BUDGETS[0] ("HR26AB1037") specifically for controlled budget-cap testing
    car = CAR_BUDGETS[0] if po_idx in (146, 147, 148) else CAR_BUDGETS[(po_idx % 39) + 1]

    qty = random.choice([2, 4, 5, 6, 8, 10]) if vendor["category"] in ("Paint", "Tyres", "Spare Parts") else 1

# Ensure POs 105–109 have a genuine short-receipt test case
    if 105 <= po_idx <= 109:
        qty = 3

    if po_idx in (146, 147, 148):
        qty = 6  # Controlled high spend on HR26AB1037

    unit_price = vendor["base_price"]
    po_date = BASE_DATE + timedelta(days=(po_idx % 60))
    gr_date = po_date + timedelta(days=random.randint(1, 3))

    # For POs 105..109, vendor only delivered (qty - 2) units on the Goods Receipt!
    received_qty = max(1, qty - 2) if (105 <= po_idx <= 109) else qty

    PURCHASE_ORDERS.append({
        "po_number": po_number,
        "po_date": po_date.strftime("%Y-%m-%d"),
        "vendor_id": vendor["vendor_id"],
        "vendor_name": vendor["name"],
        "vendor_gstin": vendor["gstin"],
        "car_reg_no": car["car_reg_no"],
        "item_description": vendor["item_desc"],
        "hsn_sac": vendor["hsn_sac"],
        "ordered_qty": qty,
        "agreed_unit_price": f"{unit_price:.2f}",
        "po_taxable_value": f"{qty * unit_price:.2f}",
        "po_status": "OPEN"
    })

    GOODS_RECEIPTS.append({
        "gr_number": gr_number,
        "po_number": po_number,
        "gr_date": gr_date.strftime("%Y-%m-%d"),
        "vendor_id": vendor["vendor_id"],
        "car_reg_no": car["car_reg_no"],
        "received_qty": received_qty,
        "quality_status": "ACCEPTED"
    })
    
    
# scripts/generate_data.py — SECTION C: 200 Invoices (150 Clean + 50 Errors)
def compute_taxes(taxable, state_code, force_wrong_split=False, force_wrong_math=False):
    is_intra = (state_code == BUYER_STATE_CODE)
    if force_wrong_split:
        is_intra = not is_intra
    rate = 0.24 if force_wrong_math else 0.18
    if is_intra:
        cgst = round(taxable * (rate / 2), 2)
        sgst = round(taxable * (rate / 2), 2)
        igst = 0.0
    else:
        cgst = 0.0
        sgst = 0.0
        igst = round(taxable * rate, 2)
    total = round(taxable + cgst + sgst + igst, 2)
    return cgst, sgst, igst, total
INVOICES = []
GROUND_TRUTH = []

for inv_idx in range(1, 201):
    file_id = f"INV_{inv_idx:04d}"
    pdf_filename = f"{file_id}.pdf"
    layout_type = ((inv_idx - 1) % 3) + 1  # Cycles 1, 2, 3

    # Map invoice to a base PO
    if inv_idx <= 145:
        base_po_idx = inv_idx
    elif 146 <= inv_idx <= 150:
        # Clean invoices use POs 141..145 so POs 146..148 stay reserved for OVER_CAR_BUDGET
        base_po_idx = inv_idx - 5
    elif 156 <= inv_idx <= 160:
        base_po_idx = 105 + (inv_idx - 156)  # POs 105..109 have lower received_qty on GR
    elif 194 <= inv_idx <= 196:
        base_po_idx = 146 + (inv_idx - 194)  # POs 146..148 belong to tight-budget car HR26AB1037
    else:
        base_po_idx = ((inv_idx * 3) % 100) + 1

    po = PURCHASE_ORDERS[base_po_idx - 1]
    vendor = next(v for v in VENDORS if v["vendor_id"] == po["vendor_id"])

    # Defaults from clean PO
    vendor_name = vendor["name"]
    gstin = vendor["gstin"]
    state_code = vendor["state_code"]
    bank_acc = vendor["bank_account"]
    ifsc = vendor["ifsc"]
    po_number = po["po_number"]
    car_reg_no = po["car_reg_no"]
    item_desc = po["item_description"]
    hsn_sac = po["hsn_sac"]
    qty = int(po["ordered_qty"])
    unit_price = float(po["agreed_unit_price"])
    inv_date_obj = datetime.strptime(po["po_date"], "%Y-%m-%d") + timedelta(days=5)
    vendor_inv_no = f"BILL/{vendor['vendor_id']}/{2026000 + inv_idx}"

    error_types = []
    notes = "Clean 3-way match"
    wrong_split = False
    wrong_math = False

    # 141..150: Tricky clean invoices (+0.35% unit price rounding, inside 1% tolerance)
    if 141 <= inv_idx <= 150:
        unit_price = round(unit_price * 1.0035, 2)
        notes = "Clean (0.35% rounding variance within 1% tolerance)"

    # 151..155: PRICE_MISMATCH
    elif 151 <= inv_idx <= 155:
        unit_price = round(unit_price * 1.12, 2)
        error_types.append("PRICE_MISMATCH")
        notes = "Unit price inflated by +12% over PO"

    # 156..160: QTY_MISMATCH (POs 105..109 have received_qty = ordered_qty - 2)
    elif 156 <= inv_idx <= 160:
        error_types.append("QTY_MISMATCH")
        notes = "Billed full PO qty but Goods Receipt shows 2 fewer units received"

    # 161..164: EXACT_DUPLICATE (clones invoices 10..13)
    elif 161 <= inv_idx <= 164:
        orig = INVOICES[10 + (inv_idx - 161)]
        vendor_name, gstin, state_code = orig["vendor_name"], orig["vendor_gstin"], orig["state_code"]
        bank_acc, ifsc, po_number = orig["bank_account"], orig["ifsc"], orig["po_number"]
        car_reg_no, item_desc, hsn_sac = orig["car_reg_no"], orig["item_description"], orig["hsn_sac"]
        qty, unit_price = orig["qty"], orig["unit_price"]
        vendor_inv_no = orig["vendor_invoice_no"]
        error_types.append("EXACT_DUPLICATE")
        notes = f"Exact duplicate of {orig['file_id']} ({vendor_inv_no})"

    # 165..168: NEAR_DUPLICATE (clones invoices 20..23 with '-A' suffix and +1 day)
    elif 165 <= inv_idx <= 168:
        orig = INVOICES[20 + (inv_idx - 165)]
        vendor_name, gstin, state_code = orig["vendor_name"], orig["vendor_gstin"], orig["state_code"]
        bank_acc, ifsc, po_number = orig["bank_account"], orig["ifsc"], orig["po_number"]
        car_reg_no, item_desc, hsn_sac = orig["car_reg_no"], orig["item_description"], orig["hsn_sac"]
        qty, unit_price = orig["qty"], orig["unit_price"]
        vendor_inv_no = orig["vendor_invoice_no"] + "-A"
        inv_date_obj = datetime.strptime(orig["invoice_date_iso"], "%Y-%m-%d") + timedelta(days=1)
        error_types.append("NEAR_DUPLICATE")
        notes = f"Near duplicate of {orig['file_id']} with '-A' suffix"

    # 169..172: MISSING_PO
    elif 169 <= inv_idx <= 172:
        po_number = f"PO-9999{inv_idx}"
        error_types.append("MISSING_PO")
        notes = "PO number does not exist in purchase_orders.csv"

    # 173..176: UNKNOWN_VENDOR
    elif 173 <= inv_idx <= 176:
        vendor_name = "QuickFix Unregistered Garage"
        gstin = "06AAACQ9999Z1Z9"
        error_types.append("UNKNOWN_VENDOR")
        notes = "Vendor and GSTIN not in Vendor Master"

    # 177..180: WRONG_GST_SPLIT
    elif 177 <= inv_idx <= 180:
        wrong_split = True
        error_types.append("WRONG_GST_SPLIT")
        notes = "Charged IGST on intra-state or CGST/SGST on inter-state"

    # 181..184: WRONG_GST_MATH
    elif 181 <= inv_idx <= 184:
        wrong_math = True
        error_types.append("WRONG_GST_MATH")
        notes = "GST calculated at 24% instead of 18%"

    # 185..188: INVALID_GSTIN
    elif 185 <= inv_idx <= 188:
        gstin = gstin[:13] + "X"  # 14th char must be 'Z' and length must be 15 (this is 14 chars)
        error_types.append("INVALID_GSTIN")
        notes = "Malformed 14-char GSTIN without Z at position 14"

    # 189..193: BANK_CHANGE
    elif 189 <= inv_idx <= 193:
        bank_acc = "99990000111122"
        ifsc = "SBIN0099999"
        error_types.append("BANK_CHANGE")
        notes = "Bank account does not match approved Vendor Master account"

    # 194..196: OVER_CAR_BUDGET
    elif 194 <= inv_idx <= 196:
        # POs 146..148 are on HR26AB1037 (budget Rs 25,000); make each invoice exceed the cap
        unit_price = 4800.0
        PURCHASE_ORDERS[base_po_idx - 1]["agreed_unit_price"] = f"{unit_price:.2f}"
        PURCHASE_ORDERS[base_po_idx - 1]["po_taxable_value"] = f"{qty * unit_price:.2f}"
        error_types.append("OVER_CAR_BUDGET")
        notes = "Invoice pushes HR26AB1037 over its Rs 25,000 refurbishment budget"

    # 197..198: Compound Error 1 (PRICE_MISMATCH + BANK_CHANGE)
    elif 197 <= inv_idx <= 198:
        unit_price = round(unit_price * 1.15, 2)
        bank_acc = "88887777666655"
        error_types.extend(["PRICE_MISMATCH", "BANK_CHANGE"])
        notes = "Compound error: +15% price inflation AND unapproved bank account"

    # 199..200: Compound Error 2 (QTY_MISMATCH + WRONG_GST_SPLIT)
    elif 199 <= inv_idx <= 200:
        qty = qty + 3
        wrong_split = True
        error_types.extend(["QTY_MISMATCH", "WRONG_GST_SPLIT"])
        notes = "Compound error: billed +3 extra units AND wrong GST tax split"

    taxable_value = round(qty * unit_price, 2)
    cgst, sgst, igst, total = compute_taxes(taxable_value, state_code, wrong_split, wrong_math)

    # Formatting variation across the 3 layouts
    date_formats = ["%d/%m/%Y", "%d-%b-%Y", "%Y-%m-%d"]
    curr_prefixes = ["Rs.", "INR", "Rs"]
    formatted_date = inv_date_obj.strftime(date_formats[(inv_idx - 1) % 3])
    curr = curr_prefixes[(inv_idx - 1) % 3]

    inv_record = {
        "file_id": file_id,
        "file_name": pdf_filename,
        "layout_type": layout_type,
        "vendor_invoice_no": vendor_inv_no,
        "invoice_date_display": formatted_date,
        "invoice_date_iso": inv_date_obj.strftime("%Y-%m-%d"),
        "vendor_name": vendor_name,
        "vendor_gstin": gstin,
        "state_code": state_code,
        "po_number": po_number,
        "car_reg_no": car_reg_no,
        "item_description": item_desc,
        "hsn_sac": hsn_sac,
        "qty": qty,
        "unit_price": unit_price,
        "taxable_value": taxable_value,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "total_amount": total,
        "bank_account": bank_acc,
        "ifsc": ifsc,
        "currency_prefix": curr,
    }
    INVOICES.append(inv_record)

    is_error = 1 if error_types else 0
    GROUND_TRUTH.append({
        "file_id": file_id,
        "file_name": pdf_filename,
        "vendor_invoice_no": vendor_inv_no,
        "po_number": po_number,
        "car_reg_no": car_reg_no,
        "is_error": is_error,
        "error_types": "|".join(error_types) if error_types else "NONE",
        "expected_decision": "FLAG_FOR_REVIEW" if is_error else "AUTO_APPROVE",
        "notes": notes
    })
    
    
# scripts/generate_data.py — SECTION D: 3-Layout PDF Renderer & File Export
def render_invoice_pdf(inv):
    path = os.path.join(INVOICE_DIR, inv["file_name"])
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    curr = inv["currency_prefix"]
    layout = inv["layout_type"]

    # Mandatory Synthetic Watermark Header on every layout
    c.setFont("Helvetica-Bold", 9)
    c.drawString(40, h - 25, "[SYNTHETIC PORTFOLIO DATA - NOT A REAL TAX INVOICE]")

    if layout == 1:
        # LAYOUT 1: Corporate Standard Table
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, h - 55, inv["vendor_name"])
        c.setFont("Helvetica", 10)
        c.drawString(40, h - 72, f"Supplier GSTIN: {inv['vendor_gstin']}")
        c.drawString(40, h - 88, f"Bill To: {BUYER_NAME} (GSTIN: {BUYER_GSTIN})")

        c.drawString(350, h - 55, f"Invoice No: {inv['vendor_invoice_no']}")
        c.drawString(350, h - 72, f"Invoice Date: {inv['invoice_date_display']}")
        c.drawString(350, h - 88, f"Ref PO No: {inv['po_number']}")
        c.drawString(350, h - 104, f"Vehicle Reg No: {inv['car_reg_no']}")

        c.line(40, h - 120, w - 40, h - 120)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(40, h - 140, "Description | HSN/SAC | Qty | Unit Price | Taxable Value")
        c.line(40, h - 148, w - 40, h - 148)

        c.setFont("Helvetica", 10)
        c.drawString(40, h - 168, f"{inv['item_description']} | {inv['hsn_sac']} | {inv['qty']} | {curr} {inv['unit_price']:,.2f} | {curr} {inv['taxable_value']:,.2f}")

        c.line(40, h - 190, w - 40, h - 190)
        c.drawString(330, h - 215, f"Taxable Subtotal: {curr} {inv['taxable_value']:,.2f}")
        c.drawString(330, h - 232, f"CGST (9%): {curr} {inv['cgst']:,.2f}")
        c.drawString(330, h - 249, f"SGST (9%): {curr} {inv['sgst']:,.2f}")
        c.drawString(330, h - 266, f"IGST (18%): {curr} {inv['igst']:,.2f}")
        c.setFont("Helvetica-Bold", 11)
        c.drawString(330, h - 288, f"Grand Total: {curr} {inv['total_amount']:,.2f}")

        c.setFont("Helvetica", 10)
        c.drawString(40, h - 330, f"Remittance Bank Account: {inv['bank_account']} | IFSC Code: {inv['ifsc']}")

    elif layout == 2:
        # LAYOUT 2: Garage Job Billing Slip (Courier, Reordered Fields)
        c.setFont("Courier-Bold", 14)
        c.drawString(40, h - 55, f"WORKSHOP TAX MEMO - {inv['vendor_name']}")
        c.setFont("Courier", 10)
        c.drawString(40, h - 75, f"Bill Number : {inv['vendor_invoice_no']}    Dated: {inv['invoice_date_display']}")
        c.drawString(40, h - 92, f"Vendor GSTIN: {inv['vendor_gstin']}")
        c.drawString(40, h - 109, f"Customer    : {BUYER_NAME}")
        c.drawString(40, h - 126, f"Car Regn #  : {inv['car_reg_no']}    Against Purchase Order: {inv['po_number']}")

        c.drawString(40, h - 155, "-------------------------------------------------------------------------")
        c.drawString(40, h - 170, "HSN/SAC | Billed Qty | Rate Per Unit | Particulars | Line Total")
        c.drawString(40, h - 185, "-------------------------------------------------------------------------")
        c.drawString(40, h - 205, f"{inv['hsn_sac']} | {inv['qty']} Nos | {curr} {inv['unit_price']:.2f} | {inv['item_description']} | {curr} {inv['taxable_value']:.2f}")
        c.drawString(40, h - 225, "-------------------------------------------------------------------------")

        c.drawString(40, h - 250, f"Net Taxable Amount : {curr} {inv['taxable_value']:.2f}")
        c.drawString(40, h - 267, f"Add CGST           : {curr} {inv['cgst']:.2f}")
        c.drawString(40, h - 284, f"Add SGST           : {curr} {inv['sgst']:.2f}")
        c.drawString(40, h - 301, f"Add IGST           : {curr} {inv['igst']:.2f}")
        c.setFont("Courier-Bold", 11)
        c.drawString(40, h - 322, f"NET PAYABLE TOTAL  : {curr} {inv['total_amount']:.2f}")

        c.setFont("Courier", 10)
        c.drawString(40, h - 360, f"Pay to A/C No: {inv['bank_account']} (Bank IFSC: {inv['ifsc']})")

    else:
        # LAYOUT 3: Modern Vendor Statement (Times-Roman, Vehicle Banner First)
        c.setFont("Times-Bold", 15)
        c.drawString(40, h - 55, "TAX INVOICE & REFURBISHMENT BILL")
        c.setFont("Times-Roman", 11)
        c.drawString(40, h - 78, f"Vehicle Registration: {inv['car_reg_no']}   |   PO Reference: {inv['po_number']}")
        c.drawString(40, h - 96, f"Issued By: {inv['vendor_name']} (GSTIN: {inv['vendor_gstin']})")
        c.drawString(40, h - 114, f"Invoice Ref: {inv['vendor_invoice_no']}   |   Date of Issue: {inv['invoice_date_display']}")
        c.drawString(40, h - 132, f"Billed To: {BUYER_NAME}")

        c.line(40, h - 145, w - 40, h - 145)
        c.setFont("Times-Bold", 11)
        c.drawString(40, h - 165, "Service / Part Description | Unit Rate | Quantity | HSN/SAC | Subtotal")
        c.setFont("Times-Roman", 11)
        c.drawString(40, h - 188, f"{inv['item_description']} | {curr} {inv['unit_price']:,.2f} | {inv['qty']} | {inv['hsn_sac']} | {curr} {inv['taxable_value']:,.2f}")
        c.line(40, h - 205, w - 40, h - 205)

        c.drawString(40, h - 230, f"Tax Summary -> Taxable: {curr} {inv['taxable_value']:,.2f} | CGST: {curr} {inv['cgst']:,.2f} | SGST: {curr} {inv['sgst']:,.2f} | IGST: {curr} {inv['igst']:,.2f}")
        c.setFont("Times-Bold", 12)
        c.drawString(40, h - 255, f"Total Invoice Value: {curr} {inv['total_amount']:,.2f}")
        c.setFont("Times-Roman", 10)
        c.drawString(40, h - 290, f"Settlement Bank Details -> Account Number: {inv['bank_account']} , IFSC: {inv['ifsc']}")

    c.save()


if __name__ == "__main__":
    write_csv("vendors.csv", ["vendor_id", "name", "category", "hsn_sac", "state", "state_code", "gstin", "bank_account", "ifsc", "item_desc", "base_price"], VENDORS)
    write_csv("car_budgets.csv", ["car_reg_no", "model_variant", "refurb_budget_inr"], CAR_BUDGETS)
    write_csv("purchase_orders.csv", ["po_number", "po_date", "vendor_id", "vendor_name", "vendor_gstin", "car_reg_no", "item_description", "hsn_sac", "ordered_qty", "agreed_unit_price", "po_taxable_value", "po_status"], PURCHASE_ORDERS)
    write_csv("goods_receipts.csv", ["gr_number", "po_number", "gr_date", "vendor_id", "car_reg_no", "received_qty", "quality_status"], GOODS_RECEIPTS)
    write_csv("ground_truth.csv", ["file_id", "file_name", "vendor_invoice_no", "po_number", "car_reg_no", "is_error", "error_types", "expected_decision", "notes"], GROUND_TRUTH)

    for inv in INVOICES:
        render_invoice_pdf(inv)
    print(f"Generated {len(INVOICES)} synthetic PDF invoices in data/invoices/ across 3 layouts.")

    # Summary Breakdown
    clean_cnt = sum(1 for g in GROUND_TRUTH if g["is_error"] == 0)
    err_cnt = sum(1 for g in GROUND_TRUTH if g["is_error"] == 1)
    print(f"Summary -> Clean: {clean_cnt} (includes 10 within-tolerance rounding) | Planted Errors: {err_cnt}")