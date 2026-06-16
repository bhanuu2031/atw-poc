# 🏢 Dealer Intelligence Agent

### Phase 0 — Proof of Concept

> An AI-powered dealer health scoring and natural language analytics platform built on **FastAPI**, **React**, and **Groq AI**. Scores 25 dealers across 5 health dimensions, visualises performance with interactive charts, and lets you query your dealer portfolio in plain English.

---

## 📸 App Screenshots

### Dashboard — 25 Dealers with Live Health Scores
![Dealer Dashboard](./screenshots/dashboard.png)

### Dealer Detail — Radar Chart + Explainability Breakdown
![Dealer Detail](./screenshots/dealer_detail.png)

### AI Chat — Groq Agent Answering in Natural Language
![AI Chat](./screenshots/chat_response.png)

---

## ✨ Features

### 🗂️ Dealer Portfolio Dashboard
- **25 realistic dealers** across 6 Australian regions (NSW, VIC, QLD, WA, SA, TAS, NT, ACT)
- **4 live stats cards** — Total Dealers, Avg Health Score, Platinum count, At-Risk count
- **Tier filter tabs** — filter by 💎 Platinum / 🥇 Gold / 🥈 Silver / 🥉 Bronze / ⚠️ At-Risk
- **Sortable table** — click any column header to sort ascending/descending (Dealer, Tier, Score, Account Manager, Region)
- **Animated score bars** — color-coded red → amber → green based on score
- **Tier badges** with icons and per-tier accent colours
- **Low confidence badge** ⚡ flags dealers with fewer than 3 recorded orders
- **Refresh Scores** button — forces full rescore and SQLite cache refresh

### 🔍 Dealer Detail View
Slide-in overlay when you click any dealer row:
- **Header** — name, region, account manager, dealer ID, tier badge, composite score
- **Risk Flag Chips** — red pills listing active risk reasons
- **Dimension Radar Chart** — spider/radar chart (Recharts) across all 5 dimensions
- **5 Dimension Breakdown Cards** — score + weight + plain-English explanation per dimension
- **Weighted Contribution Bar** — shows how each dimension's weighted score sums to the final composite

### 🤖 AI Chat Agent (Groq)
- Powered by **Groq** (`llama-3.3-70b-versatile`) with native tool use
- **5 built-in tools** the agent calls autonomously:
  | Tool | Description |
  |------|-------------|
  | `get_dealer_score` | Full score breakdown for a specific dealer |
  | `list_dealers` | All dealers, optionally filtered by tier |
  | `compare_dealers` | Side-by-side comparison of two dealers |
  | `get_at_risk_dealers` | At-Risk + Bronze dealers with risk reasons |
  | `get_dealer_summary` | Portfolio-wide stats and tier distribution |
- **Typing indicator** — animated dots while the agent is thinking
- **Markdown rendering** — bold, bullets, code rendered natively in chat bubbles
- **Quick-prompt chips** — 6 one-click starter queries shown on empty chat
- **Enter to send** (Shift+Enter for new line)
- **Auto-trigger** — clicking a dealer row automatically asks the agent about that dealer
- **Session memory** — the agent retains full conversation context per session

### ⚙️ Scoring Engine
A 5-dimension weighted composite score (0–100):

| Dimension | Weight | Logic |
|-----------|--------|-------|
| 📈 Growth & Volume | 30% | YoY unit growth; +5 bonus if >8 orders/year |
| 💳 Payment Health | 25% | DSO bands, on-time rate, credit utilisation |
| 🤝 Engagement | 20% | Days since last order + last contact |
| 🗂️ Product Mix | 15% | Distinct product categories ordered |
| 🚩 Risk Flags | 10% | Volume drop, lengthening DSO, known flags |

**Tier Thresholds:**

| Score | Tier |
|-------|------|
| 80 – 100 | 💎 Platinum |
| 65 – 79 | 🥇 Gold |
| 50 – 64 | 🥈 Silver |
| 35 – 49 | 🥉 Bronze |
| 0 – 34 | ⚠️ At-Risk |

### 🗄️ SQLite Caching Layer
- Scores are cached in `backend/db/scores.db`
- **1-hour TTL** — serves cached scores without recomputing
- **Auto pre-warmed** on server startup — all 25 scores cached immediately
- Cache invalidated on "Refresh Scores" or by calling `POST /api/scores/refresh`

### 🔌 D365-Ready Architecture
The D365 integration layer is fully scaffolded and ready to activate:
- OAuth 2.0 Client Credentials flow (Azure Entra ID) — `d365/connector.py`
- OData data fetcher with dummy/live routing — `d365/fetcher.py`
- Flip `USE_DUMMY_DATA=false` in `.env` and add credentials to go live

---

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────────┐
│                  React Frontend  (port 3000)               │
│   Dashboard Panel (55%)          │   AI Chat Panel (45%)  │
│   ├── Stats Row                  │   ├── Message Thread   │
│   ├── Tier Filter Tabs           │   ├── Typing Indicator │
│   ├── Sortable Dealer Table      │   ├── Quick Prompts    │
│   └── Dealer Detail Overlay      │   └── Chat Input       │
└────────────────────────────────────────────────────────────┘
                            │ HTTP / REST
┌────────────────────────────────────────────────────────────┐
│                  FastAPI Backend  (port 8000)              │
│   ├── Scoring Engine (5 dimensions, weighted)             │
│   ├── SQLite Cache  (1-hour TTL, auto pre-warm)           │
│   ├── Groq AI Agent (tool use, session memory)            │
│   └── D365 Connector Stub (OAuth 2.0, OData)             │
└────────────────────────────────────────────────────────────┘
                            │
┌────────────────────────────────────────────────────────────┐
│               Data Layer                                   │
│   USE_DUMMY_DATA=true  →  25 dummy dealers                │
│   USE_DUMMY_DATA=false →  Microsoft Dynamics 365          │
└────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
atw-poc/
├── .env                          # Environment variables
├── backend/
│   ├── main.py                   # FastAPI application entry point
│   ├── requirements.txt          # Python dependencies
│   ├── dummy_data/
│   │   └── dealers.py            # 25 realistic dummy dealer records
│   ├── scoring/
│   │   └── engine.py             # 5-dimension health scoring engine
│   ├── db/
│   │   ├── cache.py              # SQLite caching layer (1-hour TTL)
│   │   └── scores.db             # SQLite database (auto-created)
│   ├── agent/
│   │   └── chat.py               # Groq AI agent with 5 tools
│   └── d365/
│       ├── connector.py          # Azure Entra OAuth 2.0 (stub)
│       └── fetcher.py            # Dummy ↔ D365 data router
├── frontend/
│   ├── package.json
│   └── src/
│       ├── App.js                # Root component + state management
│       ├── App.css               # Two-panel layout + component styles
│       ├── index.css             # Design tokens + animations
│       └── components/
│           ├── DealerDashboard.js   # Stats, filter tabs, sortable table
│           ├── DealerDetail.js      # Radar chart + dimension cards
│           ├── ChatInterface.js     # Groq chat UI + quick prompts
│           ├── ScoreBar.js          # Animated color-coded score bar
│           └── TierBadge.js         # Tier badge with icon + color
└── venv/                         # Python virtual environment
```

---

## 🚀 Getting Started

### Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.10+ | [python.org](https://python.org) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| npm | 9+ | Included with Node.js |
| Groq API Key | — | [console.groq.com](https://console.groq.com) |

### Step 1 — Clone / Navigate to the Project

```bash
cd c:\Users\Bhanu Srivastava\Desktop\Projects\atw-poc
```

### Step 2 — Configure Environment

Edit the `.env` file in the project root:

```env
GROQ_API_KEY=your-groq-api-key-here
USE_DUMMY_DATA=true
```

> Get a free Groq API key at [console.groq.com](https://console.groq.com) — the free tier is sufficient for this POC.

### Step 3 — Start the Backend

Open a terminal and run:

```powershell
# Activate the virtual environment (Windows)
.\venv\Scripts\activate

# Navigate to backend
cd backend

# Start the FastAPI server with hot-reload
..\venv\Scripts\uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
[startup] Scored and cached 25 dealers.
```

### Step 4 — Start the Frontend

Open a **second** terminal and run:

```powershell
cd frontend
npm start
```

The browser will automatically open **http://localhost:3000**.

---

## 🌐 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Server status, data source, cache stats |
| `GET` | `/api/dealers` | All 25 scored dealers |
| `GET` | `/api/dealers/{id}` | Single dealer with full score breakdown |
| `POST` | `/api/scores/refresh` | Force rescore + clear SQLite cache |
| `GET` | `/api/tiers/summary` | Tier distribution + at-risk list |
| `POST` | `/api/chat` | Send chat message → AI reply |
| `POST` | `/api/chat/clear` | Clear a session's conversation history |

**Interactive docs:** http://localhost:8000/docs (Swagger UI)

### Example: Get All Dealers
```bash
curl http://localhost:8000/api/dealers
```

### Example: Chat with the Agent
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "demo", "message": "Who are my at-risk dealers?"}'
```

### Example: Get Dealer Detail
```bash
curl http://localhost:8000/api/dealers/DLR-003
```

---

## 🎨 Design System

Built with **custom premium CSS** (zero external UI libraries):

| Token | Value | Usage |
|-------|-------|-------|
| Background | `#080c14` | Page base |
| Card | `#111827` | Glassmorphism panels |
| Accent | `#6366f1 → #8b5cf6` | Buttons, highlights |
| Platinum | `#67e8f9` (cyan) | Tier badge |
| Gold | `#fbbf24` (amber) | Tier badge |
| Silver | `#94a3b8` (slate) | Tier badge |
| Bronze | `#fb923c` (orange) | Tier badge |
| At-Risk | `#f87171` (red) | Tier badge + risk chips |
| Score High | `#34d399` (green) | Score ≥80 |
| Score Mid | `#fbbf24` (amber) | Score 50–79 |
| Score Low | `#f87171` (red) | Score <50 |
| Font | Inter (Google Fonts) | All text |

**Effects:** Glassmorphism (`backdrop-filter: blur(20px)`), ambient radial gradient mesh background, smooth `fadeInUp` animations, `typing-dot` animation, score bar fill transitions, row hover glow.

---

## 🔌 Connecting to Microsoft Dynamics 365

When you have D365 access, activate the live integration:

### 1. Update `.env`

```env
GROQ_API_KEY=your-groq-api-key
USE_DUMMY_DATA=false

AZURE_TENANT_ID=your-azure-tenant-id
AZURE_CLIENT_ID=your-app-registration-client-id
AZURE_CLIENT_SECRET=your-client-secret
D365_INSTANCE_URL=https://your-org.crm6.dynamics.com
```

### 2. Register an Azure App

1. Go to **Azure Portal → App Registrations → New Registration**
2. Add API permission: **Dynamics CRM → user_impersonation**
3. Create a **client secret** and note the value
4. In your D365 org, go to **Settings → Security → Users** and add the app as an application user with a security role

### 3. Implement Live Fetcher

Open `backend/d365/fetcher.py` and implement the live OData queries in the `get_dealers()` function — the scoring engine, cache, and chat agent work identically on real data.

---

## 🤖 Sample Chat Queries

Try these in the chat panel:

```
Who are my at-risk dealers?
Show all Platinum tier dealers
Compare DLR-001 and DLR-003
What is the portfolio average score?
Which dealer has the best payment health?
Summarise the dealer portfolio
Tell me about Apex Motors Sydney
What are the risk flags for DLR-009?
Which dealers have high DSO?
Who is the top performer in QLD?
```

---

## 📊 Dealer Score Results (Dummy Data)

| Dealer | Region | Tier | Score |
|--------|--------|------|-------|
| Pinnacle Car Group Brisbane | QLD | 💎 Platinum | 98.2 |
| Titan Auto Group Parramatta | NSW | 💎 Platinum | 97.4 |
| Velocity Cars Gold Coast | QLD | 💎 Platinum | 96.4 |
| Crossroads Motors Geelong | VIC | 💎 Platinum | 95.2 |
| Apex Motors Sydney | NSW | 💎 Platinum | 93.4 |
| Prestige Drive Penrith | NSW | 💎 Platinum | 92.4 |
| Coastal Drive Wollongong | NSW | 💎 Platinum | 86.7 |
| Ironclad Motors Launceston | TAS | 💎 Platinum | 85.6 |
| Crestwood Auto Canberra | ACT | 💎 Platinum | 84.5 |
| Gulfstream Automotive Mackay | QLD | 💎 Platinum | 82.7 |
| Metro Wheels Adelaide | SA | 💎 Platinum | 82.2 |
| River City Auto Ipswich | QLD | 🥇 Gold | 79.0 |
| Shoreline Auto Mandurah | WA | 🥇 Gold | 75.3 |
| Pacific Automotive Cairns | QLD | 🥇 Gold | 74.0 |
| Summit Motors Hobart | TAS | 🥇 Gold | 72.4 |
| Expressway Motors Ballarat | VIC | 🥇 Gold | 70.1 |
| Lakeside Auto Bendigo | VIC | 🥇 Gold | 66.0 |
| Blue Ridge Auto Melbourne | VIC | 🥈 Silver | 64.7 |
| Northern Star Auto Toowoomba | QLD | ⚠️ At-Risk | 29.1 |
| Harbour Motors Newcastle | NSW | ⚠️ At-Risk | 19.9 |
| Redline Auto Darwin | NT | ⚠️ At-Risk | 16.8 |
| Thunder Road Auto Townsville | QLD | ⚠️ At-Risk | 13.4 |
| Sunset Automotive Perth | WA | ⚠️ At-Risk | 13.1 |
| Emerald Auto Rockhampton | QLD | ⚠️ At-Risk | 11.1 |
| Outback Motors Alice Springs | NT | ⚠️ At-Risk | 7.6 |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend Framework | React 19 |
| Charts | Recharts |
| HTTP Client | Axios |
| Backend Framework | FastAPI |
| ASGI Server | Uvicorn |
| AI Provider | Groq (`llama-3.3-70b-versatile`) |
| Caching | SQLite (built-in Python `sqlite3`) |
| CRM Integration | Microsoft Dynamics 365 (Dataverse OData v4) |
| Auth | Azure Entra ID (OAuth 2.0 Client Credentials) |
| Styling | Custom CSS (dark mode, glassmorphism) |
| Font | Inter (Google Fonts) |

---

## 📋 Developer Notes

- Always keep `USE_DUMMY_DATA=true` until D365 access is confirmed and tested.
- Dataverse OData returns dates in ISO 8601 UTC — convert to local timezone before calculating DSO or days-since metrics.
- Dealers with fewer than 3 orders are flagged `low_confidence=true` and shown with a ⚡ badge.
- The Groq agent sends the full conversation history on every turn — `chat.py` maintains this as a list per session ID.
- **Never commit `.env` to Git.** The `.gitignore` already excludes it.
- Dataverse API rate limit: **6,000 requests per 5 minutes per user** — the SQLite cache prevents hitting this in production.
- The Copilot Studio embedding (Use Case 3) is **out of scope for this POC**.
- If D365 access is delayed, present the full POC on dummy data — the scoring logic is identical, only the data source changes.

---

## 🗺️ Roadmap — What Comes After Phase 0

| Phase | Feature |
|-------|---------|
| **Phase 1** | Live D365 Dataverse integration |
| **Phase 2** | Reorder pattern forecasting (Azure ML) |
| **Phase 3** | NL2Query over all D365 entities |
| **Phase 4** | Power Automate alerts for At-Risk dealers |
| **Phase 5** | Copilot Studio embedding + D365 write-back |

---

## 📄 License

Internal POC — not for public distribution.

---

*Built with ❤️ — Dealer Intelligence Agent, Phase 0 POC*
