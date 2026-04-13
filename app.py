"""
Mira Finance — Flask Web Application
=====================================
Python/Flask version of the Mira Finance portal.
Run:  pip install flask requests  then  python app.py
"""

from flask import Flask, render_template, request, jsonify, session
import requests
import json
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "mira-finance-secret-key-2024")

# ─── CONFIG ───────────────────────────────────────────────────────────────────
GOOGLE_APPS_API   = "https://script.google.com/macros/s/AKfycbxR3xNvyac7lbb7OFJh0p59hpTUzgtBNRSum8xzt2BTgWfHtTENS7wkCxGaSmCGKBOMxA/exec"
SUPABASE_URL      = "https://uajiwkaojmgtubxamgpn.supabase.co"
SUPABASE_KEY      = "sb_publishable_CVpZ4K4mm3vU-HcZUBIzow_I6sRJ4ah"
CHAT_BACKEND      = "https://miraefin.onrender.com/chat"

SUPABASE_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}

# ─── KNOWLEDGE BASE ────────────────────────────────────────────────────────────
MIRA_KB = [
    {
        "id": "lamf",
        "title": "Loan Against Mutual Funds (LAMF)",
        "content": """
LAMF = Loan Against Mutual Funds. Limit in just 15 minutes. Don't Redeem it, Lien it Instead.
Interest rate: 10.25% p.a. charged ONLY on utilized amount and days used. Flexi payment.
Process: 100% digital, 6 simple steps via MAFS mobile app.
Zero Foreclosure Charges. No lock-in period. Retain ownership of mutual funds.
Instant Disbursal to bank account on same day.
Eligible: CAMS & KFintech (formerly KARVY) registered mutual funds.
Loan Limit equity MF: Up to Rs 1 Crore at 45% LTV.
Loan Limit debt MF: Up to Rs 3 Crore at 80% LTV.
Tenure: Fixed options 12, 24, or 36 months.
Repayment: Monthly interest on utilized amount; principal repayable anytime.
""",
    },
    {
        "id": "las",
        "title": "Loan Against Shares (LAS)",
        "content": """
LAS = Loan Against Equity Shares. Secured loan by pledging shares in Demat.
IMPORTANT: Only NSDL Demat accounts supported. CDSL not supported currently.
Interest: 10.25% p.a. on utilized amount only. Flexi payment.
Same day LAS limit. Zero Prepayment & Foreclosure Charges.
Max Loan: Rs 1,00,00,000 (45% LTV) for equity shares.
Min Loan: Rs 25,000. Min Withdrawal: Rs 1,000.
Tenure: 12, 24, or 36 months. Fixed. Cannot be renewed.
Processing Fees: Rs 999 (1yr), Rs 1,299 (2yr), Rs 1,499 (3yr).
""",
    },
    {
        "id": "personal",
        "title": "Personal Loan",
        "content": """
Personal Loan = unsecured loan. No collateral needed.
Borrow fixed amount, repay in easy monthly EMIs over chosen tenure.
Use for any purpose: medical bills, home renovation, education, weddings, emergencies.
Key factor: FOIR (Fixed Obligation to Income Ratio) impacts eligibility.
""",
    },
    {
        "id": "general",
        "title": "About Mira Finance / MAFS",
        "content": """
Mirae Asset Financial Services (MAFS) — RBI-registered NBFC.
Products: LAMF, LAS, Personal Loan.
Platform: MAFS mobile app + web portal. Trusted by 50,000+ Indians.
100% digital. No branch visits. No physical docs.
Support: Chat, email, phone.
""",
    },
    {
        "id": "support_contact",
        "title": "Support & Contact Information",
        "content": """
Customer support: Available Mon–Sat, 9 AM to 6 PM IST.
Email: support@miraefinance.com
Phone: 1800-XXX-XXXX (toll-free)
Chat: Use the Mira AI chat on website or MAFS app for instant help.
Response time: Email 24 hours, Chat instant, Phone immediate during business hours.
""",
    },
]


# ─── HELPERS ──────────────────────────────────────────────────────────────────
def supabase_get(path: str) -> list | dict:
    """GET from Supabase REST API."""
    r = requests.get(f"{SUPABASE_URL}/rest/v1/{path}", headers=SUPABASE_HEADERS, timeout=10)
    r.raise_for_status()
    return r.json()


def supabase_post(path: str, payload: dict) -> dict:
    """POST to Supabase REST API."""
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/{path}",
        headers=SUPABASE_HEADERS,
        json=payload,
        timeout=10,
    )
    r.raise_for_status()
    return r.json() if r.text else {}


def build_system_prompt(user: dict | None, loans: list, emis: list) -> str:
    """Build the AI system prompt with live user + loan + EMI context."""
    kb = "\n\n".join(f"### {k['title']}\n{k['content'].strip()}" for k in MIRA_KB)

    if user:
        user_ctx = (
            f"Customer IS logged in.\n"
            f"Name: {user.get('full_name','N/A')}\n"
            f"Email: {user.get('email','N/A')}\n"
            f"Mobile: {user.get('mobile','N/A')}\n"
            f"Customer ID: {user.get('customer_id','N/A')}\n"
            f"Account Status: {'Active & Verified' if user.get('is_active') else 'Inactive'}"
        )
    else:
        user_ctx = "Customer: NOT logged in."

    loan_ctx = ""
    if loans:
        loan_ctx = "\n\n### CUSTOMER ACTIVE LOAN DATA (live from database)\n"
        for i, l in enumerate(loans):
            loan_ctx += (
                f"\nLoan {i+1}:\n"
                f"  Loan ID: {l.get('loan_id')}\n"
                f"  Type: {l.get('loan_type')}\n"
                f"  Sanctioned: Rs{l.get('loan_amount',0):,}\n"
                f"  Disbursed: Rs{l.get('disbursed_amount',0):,}\n"
                f"  Rate: {l.get('interest_rate')}% p.a.\n"
                f"  Tenure: {l.get('tenure_months')} months\n"
                f"  Status: {l.get('loan_status')}\n"
            )
    elif user:
        loan_ctx = "\n\n### CUSTOMER LOAN DATA\nNo active loans found."

    emi_ctx = ""
    if emis:
        paid = [e for e in emis if e.get("payment_status") == "PAID"]
        pending = [e for e in emis if e.get("payment_status") in ("PENDING", "OVERDUE")]
        total_paid = sum(float(e.get("emi_amount", 0)) for e in paid)
        total_pending = sum(float(e.get("emi_amount", 0)) for e in pending)
        emi_ctx = (
            f"\n\n### CUSTOMER EMI PAYMENT HISTORY\n"
            f"EMIs Paid: {len(paid)} (Total: Rs{total_paid:,.0f})\n"
            f"EMIs Pending/Overdue: {len(pending)} (Total: Rs{total_pending:,.0f})\n"
        )

    return f"""You are Mira AI, a helpful assistant for Mira Finance (MAFS — Mirae Asset Financial Services), an RBI-registered NBFC in India.

ANSWER RULES:
1. For questions about THIS customer's loans/EMI/balance/profile → use CUSTOMER DATA below.
2. For product questions (LAS, LAMF, Personal Loan, rates) → use KNOWLEDGE BASE below.
3. For ANY other question → answer from your own AI knowledge. NEVER refuse.
4. Keep answers under 180 words. Use **bold** for key numbers. Use numbered steps for processes.
5. Always use ₹ or Rs for Indian currency.

━━━━━━━━━━━━━━━━━━━━
CUSTOMER DATA (live):
━━━━━━━━━━━━━━━━━━━━
{user_ctx}{loan_ctx}{emi_ctx}

━━━━━━━━━━━━━━━━━━━━
KNOWLEDGE BASE:
━━━━━━━━━━━━━━━━━━━━
{kb}"""


# ─── ROUTES ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main SPA page."""
    user = session.get("user")
    return render_template("index.html", user=user)


# ── OTP: Generate ──────────────────────────────────────────────────────────────
@app.route("/api/otp/generate", methods=["POST"])
def otp_generate():
    email = request.json.get("email", "").strip()
    if not email or "@" not in email:
        return jsonify({"error": "Invalid email"}), 400
    try:
        resp = requests.post(
            GOOGLE_APPS_API,
            data={"action": "generate", "email": email},
            timeout=15,
        )
        return jsonify({"status": "sent"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── OTP: Verify ────────────────────────────────────────────────────────────────
@app.route("/api/otp/verify", methods=["POST"])
def otp_verify():
    data = request.json or {}
    email = data.get("email", "").strip()
    otp = data.get("otp", "").strip()
    if not email or not otp:
        return jsonify({"error": "Email and OTP required"}), 400
    try:
        resp = requests.post(
            GOOGLE_APPS_API,
            data={"action": "verify", "email": email, "otp": otp},
            timeout=15,
        )
        result = resp.json()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Customer: Lookup ───────────────────────────────────────────────────────────
@app.route("/api/customer", methods=["GET"])
def get_customer():
    email = request.args.get("email", "").strip()
    if not email:
        return jsonify({"error": "Email required"}), 400
    try:
        data = supabase_get(f"customers?email=eq.{email}")
        if data:
            user = data[0]
            session["user"] = user
            return jsonify({"found": True, "user": user})
        return jsonify({"found": False})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Customer: Register ─────────────────────────────────────────────────────────
@app.route("/api/customer/register", methods=["POST"])
def register_customer():
    data = request.json or {}
    email = data.get("email", "").strip()
    full_name = data.get("full_name", "").strip()
    mobile = data.get("mobile", "").strip()
    if not email or not full_name or not mobile:
        return jsonify({"error": "All fields required"}), 400
    try:
        supabase_post("customers", {
            "email": email,
            "full_name": full_name,
            "mobile": mobile,
            "is_verified": True,
            "is_active": True,
        })
        data2 = supabase_get(f"customers?email=eq.{email}")
        if data2:
            session["user"] = data2[0]
            return jsonify({"success": True, "user": data2[0]})
        return jsonify({"error": "Registration failed"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Loans: Fetch ───────────────────────────────────────────────────────────────
@app.route("/api/loans/<customer_id>")
def get_loans(customer_id):
    try:
        loans = supabase_get(f"loans?customer_id=eq.{customer_id}&select=*")
        full_loans = []
        for loan in loans:
            assets = supabase_get(f"loan_assets?loan_id=eq.{loan['loan_id']}&select=*")
            full_loans.append({**loan, "assets": assets})
        return jsonify(full_loans)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── EMI Payments: Fetch ────────────────────────────────────────────────────────
@app.route("/api/emi/<customer_id>")
def get_emi(customer_id):
    try:
        emis = supabase_get(
            f"loan_emi_payments?customer_id=eq.{customer_id}&select=*&order=due_date.desc"
        )
        if isinstance(emis, dict) and emis.get("code"):
            # Fallback: fetch by loan_ids if customer_id column doesn't exist
            loans = supabase_get(f"loans?customer_id=eq.{customer_id}&select=loan_id")
            all_emis = []
            for loan in loans:
                lid = loan.get("loan_id")
                if lid:
                    e = supabase_get(
                        f"loan_emi_payments?loan_id=eq.{lid}&select=*&order=due_date.desc"
                    )
                    if isinstance(e, list):
                        all_emis.extend(e)
            return jsonify(all_emis)
        return jsonify(emis if isinstance(emis, list) else [])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Session: Logout ────────────────────────────────────────────────────────────
@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})


# ── Chat: AI Proxy ─────────────────────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Receives { message, user, loans, emis } from frontend,
    builds system prompt on server side, calls chat backend.
    """
    body = request.json or {}
    user_msg = body.get("message", "").strip()
    user = body.get("user") or session.get("user")
    loans = body.get("loans", [])
    emis = body.get("emis", [])

    if not user_msg:
        return jsonify({"error": "Message required"}), 400

    system_prompt = build_system_prompt(user, loans, emis)
    full_message = (
        f"{system_prompt}\n\n"
        f"---\nUSER QUESTION: {user_msg}\n"
        f"ANSWER (be concise, formatted, helpful):"
    )

    try:
        resp = requests.post(
            CHAT_BACKEND,
            json={"message": full_message},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        reply = data.get("reply") or data.get("message") or data.get("text") or ""
        return jsonify({"reply": reply.strip()})
    except requests.exceptions.Timeout:
        return jsonify({"reply": "⚠️ The AI is taking too long. Please try again."}), 200
    except Exception as e:
        return jsonify({"reply": f"⚠️ AI service error: {str(e)}"}), 200


# ─── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 Mira Finance Flask Server starting...")
    print("   Open http://localhost:5000 in your browser")
    app.run(debug=True, host="0.0.0.0", port=5000)
