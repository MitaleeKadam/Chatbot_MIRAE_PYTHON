# Mira Finance — Flask (Python) Web App

A full Python/Flask conversion of the Mira Finance portal.  
Same UI and functionality, now with a proper Python backend.

---

## 📁 Project Structure

```
mirafin/
├── app.py              ← Flask backend (all API routes + AI logic)
├── templates/
│   └── index.html      ← Jinja2 template (same UI wired to Flask APIs)
├── static/
│   ├── Companyicon.png ← Logo (copy from original project)
│   ├── manifest.json   ← PWA manifest (copy from original)
│   └── sw.js           ← Service worker (copy from original)
├── requirements.txt
├── Procfile            ← For Render/Heroku deployment
└── .env.example        ← Copy to .env for config
```

---

## 🚀 Quick Start

```bash
# 1. Clone / enter directory
cd mirafin

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy static assets from your original project
cp /path/to/original/Companyicon.png static/
cp /path/to/original/manifest.json static/
cp /path/to/original/sw.js static/

# 5. Run the app
python app.py

# 6. Open in browser
# → http://localhost:5000
```

---

## 🌐 API Endpoints (Flask)

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/` | Serve the main page |
| POST | `/api/otp/generate` | Send OTP via Google Apps Script |
| POST | `/api/otp/verify` | Verify OTP |
| GET | `/api/customer?email=...` | Look up customer in Supabase |
| POST | `/api/customer/register` | Register new customer |
| GET | `/api/loans/<customer_id>` | Fetch loans + assets |
| GET | `/api/emi/<customer_id>` | Fetch EMI payment records |
| POST | `/api/logout` | Clear server session |
| POST | `/api/chat` | Proxy AI chat (with system prompt built server-side) |

---

## 🔑 What Changed (HTML → Python/Flask)

| Original (Pure HTML/JS) | Flask Version |
|-------------------------|---------------|
| Supabase called directly from browser JS | Called server-side via Python `requests` |
| Google OTP API called from browser | Proxied through Flask route |
| AI system prompt built in browser JS | Built in Python `build_system_prompt()` |
| API keys exposed in browser | Keys only on server (safe!) |
| No server session | Flask `session` stores logged-in user |
| Jinja2: `{% if user %}` pre-fills state | User state injected at page load |

---

## ☁️ Deploy to Render

1. Push to GitHub
2. Create new **Web Service** on [render.com](https://render.com)
3. Set **Start command**: `gunicorn app:app`
4. Set environment variables from `.env.example`
5. Deploy 🚀

---

## 🔒 Security Notes

- API keys (Supabase, Google Apps) are now server-side only — not exposed to users
- Flask session uses a `SECRET_KEY` — set a strong random value in production
- For production, use HTTPS and set `SESSION_COOKIE_SECURE=True`
"# Chatbot_MIRAE_PYTHON" 
