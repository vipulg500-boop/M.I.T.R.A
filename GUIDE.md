# 🎓 M.I.T.R.A. — Complete Setup Guide
### Multipurpose Information & Technical Resource Assistant
**BMSIT Smart Campus Chatbot | Python FastAPI + PostgreSQL + React**

---

## 🏗️ What You're Building

```
┌─────────────────────────────────────────────────────────┐
│                    MITRA Architecture                    │
│                                                         │
│   React Frontend ──► FastAPI Backend ──► PostgreSQL DB  │
│         │                  │                            │
│         │            Dialogflow Webhook                  │
│         │            (Google AI NLP)                     │
│         │                  │                            │
│   Student opens       Handles intents,                  │
│   web app →           queries DB →                      │
│   chats with MITRA    returns answer                    │
└─────────────────────────────────────────────────────────┘
```

**What replaces what from the original guide:**
| Original (Node.js) | This Project (Python) |
|---|---|
| Node.js + Express | ✅ Python + FastAPI |
| Flutter Mobile App | ✅ React Web App (works on all devices) |
| PostgreSQL | ✅ PostgreSQL (same!) |
| Dialogflow | ✅ Dialogflow (same!) |

---

## 📁 Project Structure

```
mitra/
├── backend/
│   ├── main.py              ← FastAPI entry point
│   ├── database.py          ← PostgreSQL async connection
│   ├── models.py            ← All 11 database tables (SQLAlchemy)
│   ├── schemas.py           ← Pydantic data validation
│   ├── requirements.txt     ← Python dependencies
│   ├── .env.example         ← Config template (copy to .env)
│   ├── sql/
│   │   ├── schema.sql       ← Creates all database tables
│   │   └── seed.sql         ← Sample data for testing
│   └── routers/
│       ├── auth.py          ← Register / Login (JWT)
│       ├── exams.py         ← Exam schedules & seating
│       ├── timetable.py     ← Class timetable
│       ├── transport.py     ← Bus routes & stops
│       ├── faculty.py       ← Faculty directory
│       ├── events.py        ← College events
│       ├── chatbot.py       ← Dialogflow webhook (the brain!)
│       └── notifications.py ← Push notifications
└── frontend/
    └── index.html           ← Complete React web app
```

---

## 🧰 STEP 1 — Install Required Software

### 1.1 Python 3.11+
```bash
python --version
# Must be 3.10 or higher
```
Download from https://python.org if not installed.

### 1.2 PostgreSQL 14+
- **Windows**: https://postgresql.org/download/windows
  - Port: 5432, Username: postgres, Password: mitra@2024
- **Mac**: `brew install postgresql@14 && brew services start postgresql@14`
- **Linux**: `sudo apt install postgresql postgresql-contrib && sudo systemctl start postgresql`

### 1.3 Git
```bash
git --version
```
Download from https://git-scm.com if not installed.

---

## 🐘 STEP 2 — Set Up PostgreSQL Database

### 2.1 Create the database
```bash
# Open PostgreSQL shell
psql -U postgres

# Run these commands inside psql:
CREATE USER mitrauser WITH PASSWORD 'mitra@2024';
CREATE DATABASE mitradb OWNER mitrauser;
GRANT ALL PRIVILEGES ON DATABASE mitradb TO mitrauser;
\q
```

### 2.2 Create tables from schema
```bash
psql -U postgres -d mitradb -f backend/sql/schema.sql
# ✅ You should see 11x CREATE TABLE
```

### 2.3 Add sample/test data
```bash
psql -U postgres -d mitradb -f backend/sql/seed.sql
# ✅ You should see INSERT messages
```

---

## 🐍 STEP 3 — Backend Setup (FastAPI)

### 3.1 Create virtual environment
```bash
cd backend
python -m venv venv

# Activate:
# Mac/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

### 3.2 Install dependencies
```bash
pip install -r requirements.txt
```

### 3.3 Configure environment
```bash
# Copy the template
cp .env.example .env

# Edit .env with your values:
DATABASE_URL=postgresql+asyncpg://postgres:mitra@2024@localhost:5432/mitradb
SECRET_KEY=mitra-bmsit-super-secret-key-2024-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
FRONTEND_URL=http://localhost:5500
```

### 3.4 Run the server
```bash
uvicorn main:app --reload --port 8000
```

✅ You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Started reloader process
```

Open **http://localhost:8000/docs** — this is the interactive API explorer!

---

## 🌐 STEP 4 — Frontend Setup (React)

The frontend is a **single HTML file** — no build tools needed!

### 4.1 Open with VS Code Live Server
1. Install VS Code extension: **Live Server** by Ritwick Dey
2. Right-click `frontend/index.html` → **Open with Live Server**
3. Browser opens at `http://127.0.0.1:5500/frontend/index.html`

### 4.2 Or just double-click
Simply open `frontend/index.html` in your browser. 
Note: API calls will only work if your backend is running on port 8000.

---

## 🧪 STEP 5 — Test the System

### 5.1 Register a test student
In the frontend, click Register and use:
- **USN**: 1BY23CS217 (or any new USN)
- **Password**: test123
- **Department**: CSE

Or use the pre-seeded account (password: test123):
- USN: 1BY23CS217

### 5.2 Test via Swagger UI (http://localhost:8000/docs)

1. Click **POST /auth/login** → Try it out
2. Enter: username=1BY23CS217, password=test123
3. Copy the `access_token` from the response
4. Click **Authorize** at the top → Paste token
5. Now test any authenticated endpoint!

### 5.3 Test all endpoints with curl
```bash
# Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"usn":"1BY23CS999","name":"Test Student","email":"test@bmsit.in","password":"test123"}'

# Login
curl -X POST http://localhost:8000/auth/login \
  -d "username=1BY23CS217&password=test123"

# Get upcoming exams (use token from login)
curl http://localhost:8000/exams/upcoming \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"

# Get bus routes (no auth needed)
curl http://localhost:8000/transport/routes

# Test chatbot webhook directly
curl -X POST http://localhost:8000/chatbot/webhook \
  -H "Content-Type: application/json" \
  -d '{"queryResult":{"intent":{"displayName":"exam.internal.next"},"parameters":{}}}'
```

---

## 🤖 STEP 6 — Dialogflow Setup (Google AI)

### 6.1 Create Google Cloud project
1. Go to https://console.cloud.google.com
2. Create project: **mitra-bmsit**

### 6.2 Create Dialogflow Agent
1. Go to https://dialogflow.cloud.google.com
2. Create Agent: **MITRA-BMSIT**, Language: English, Timezone: India (IST)

### 6.3 Create these Intents
Create each intent with the training phrases listed, and **enable webhook** for each:

**Intent 1: exam.internal.next**
Training phrases:
- "when is my next internal exam"
- "next CIA exam"
- "what is my upcoming internal"
- "when is CIA-2"

**Intent 2: exam.upcoming.all**
Training phrases:
- "show all upcoming exams"
- "exam schedule"
- "what exams are coming"
- "list my exams"

**Intent 3: timetable.today**
Training phrases:
- "what are my classes today"
- "today's timetable"
- "which periods do I have today"
- "today's schedule"

**Intent 4: bus.route.query**
Training phrases:
- "show bus routes"
- "how do I get to college"
- "what buses are available"
- "bus timings"

**Intent 5: event.upcoming**
Training phrases:
- "upcoming events"
- "college fests"
- "what events are happening"
- "any events this month"

**Intent 6: faculty.contact**
Training phrases (with @sys.given-name entity for "faculty-name"):
- "contact of @sys.given-name"
- "email of professor @sys.given-name"
- "how to reach @sys.given-name"

**Intent 7: exam.seating**
Training phrases:
- "what is my seat number"
- "where do I sit for exam"
- "seating allocation"

### 6.4 Expose backend with ngrok
```bash
# Install ngrok from https://ngrok.com
ngrok http 8000

# Copy the https URL shown (e.g. https://abc123.ngrok-free.app)
```

### 6.5 Connect Dialogflow to your backend
1. In Dialogflow, click **Fulfillment** in left sidebar
2. Toggle **Webhook** to ENABLED
3. URL: `https://YOUR-NGROK-URL.ngrok-free.app/chatbot/webhook`
4. Click SAVE

### 6.6 Test in Dialogflow console
Type: "when is my next internal exam"
Expected: Real exam data from your PostgreSQL database!

---

## 🚀 STEP 7 — Deploy to Production (Free)

### 7.1 Push to GitHub
```bash
cd backend
git init
git add .
git commit -m "MITRA FastAPI Backend"
# Push to your GitHub repo
```

### 7.2 Free PostgreSQL — Neon.tech
1. Sign up at https://neon.tech (free, no credit card)
2. Create project: mitra-bmsit, Region: ap-south-1 (Mumbai)
3. Copy the connection string
4. Run schema.sql and seed.sql on Neon (use their SQL editor)

### 7.3 Deploy backend — Render.com
1. Sign up at https://render.com (free)
2. New → Web Service → Connect your GitHub repo
3. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Add Environment Variables (from your .env, using Neon DATABASE_URL)
5. Deploy!

Your backend will be live at: `https://mitra-backend.onrender.com`

### 7.4 Update Dialogflow webhook
Replace ngrok URL with: `https://mitra-backend.onrender.com/chatbot/webhook`

### 7.5 Deploy frontend — GitHub Pages (free)
```bash
# Create a separate repo for frontend
# Upload index.html
# Enable GitHub Pages in repo settings → Source: main branch
# Your app is live at: https://yourusername.github.io/mitra-frontend
```

Or use **Netlify** (drop and drag your index.html — instant free deployment!):
1. Go to https://netlify.com
2. Drag your `frontend/` folder into the deploy area
3. Done — you get a public URL instantly!

**Update the `API` variable in index.html:**
```javascript
const API = "https://mitra-backend.onrender.com";  // your Render URL
```

---

## 📋 All API Endpoints Reference

### Authentication
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /auth/register | No | Register new student |
| POST | /auth/login | No | Login, get JWT token |
| GET | /auth/me | Yes | Get current user info |

### Exams
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /exams/upcoming | Yes | All upcoming exams |
| GET | /exams/next | Yes | Next single exam |
| GET | /exams/seating | Yes | My seating allocations |

### Timetable
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /timetable/today | Yes | Today's classes |
| GET | /timetable/day?day=Monday | Yes | Classes for specific day |
| GET | /timetable/full | Yes | Full weekly timetable |

### Transport
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /transport/routes | No | All bus routes with stops |
| GET | /transport/routes/R1 | No | Specific route detail |
| GET | /transport/search?stop=Marathahalli | No | Find routes by stop |

### Faculty
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /faculty | No | All faculty |
| GET | /faculty/search?name=Ramesh | No | Search by name |

### Events
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /events/upcoming | No | Upcoming events |
| GET | /events | No | All events |

### Chatbot (Dialogflow Webhook)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /chatbot/webhook | No | Dialogflow calls this |

### Notifications
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /notifications | No | Recent notifications |
| POST | /notifications | No | Send notification (admin) |

---

## 🔑 Database Tables Summary

| Table | Purpose |
|-------|---------|
| departments | CSE, ISE, ECE, ME, CE |
| students | Student accounts (USN, name, email) |
| subjects | Course subjects (DBMS, DAA, etc.) |
| exams | CIA-1, CIA-2, SEE schedules |
| timetable | Weekly class schedule per dept/sem/section |
| faculty | Professor contacts and cabin info |
| subject_faculty | Who teaches which subject |
| bus_routes | BMSIT bus route details |
| bus_stops | Stops on each route |
| seating_allocation | Which seat for which student in which exam |
| college_events | Fests, talks, events |
| notifications | Push notification history |

---

## 🐛 Common Errors & Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `connection refused` on DB | PostgreSQL not running | Start PostgreSQL service |
| `ModuleNotFoundError` | venv not active | Run `source venv/bin/activate` |
| `401 Unauthorized` | Bad/expired token | Login again |
| `CORS error` in browser | Frontend URL not in CORS list | Add your URL to `allow_origins` in main.py |
| `422 Unprocessable Entity` | Wrong request body format | Check the /docs for correct schema |
| Dialogflow webhook fails | ngrok/Render URL wrong | Update webhook URL in Dialogflow Fulfillment |
| Tables not created | Schema not run | Run `psql -U postgres -d mitradb -f sql/schema.sql` |

---

## 🚀 Next Features to Add

1. **Admin Panel** — Add/edit exams, timetable from a web UI
2. **Attendance Tracking** — Students mark attendance via QR code
3. **Results Portal** — Upload and view exam marks
4. **Library Module** — Book availability and due dates
5. **Fee Status** — Fee payment reminders
6. **Firebase Push Notifications** — Send exam reminders to student phones
7. **WhatsApp Bot** — Integrate MITRA with WhatsApp via Twilio
8. **Voice Input** — Use Web Speech API for voice queries

---

*Built for BMSIT | Computer Science and Engineering | 2026*
*Python FastAPI + PostgreSQL + React | Replacing Node.js original*
