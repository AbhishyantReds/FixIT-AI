<div align="center">

# 🔧 FixIT AI

### AI-Powered IT Incident Resolution Engine

*Stop firefighting. Start fixing — in seconds, not hours.*

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991?style=for-the-badge&logo=openai&logoColor=white)](https://openai.com)
[![Gradio](https://img.shields.io/badge/Gradio-6.10-FF7C00?style=for-the-badge&logo=gradio&logoColor=white)](https://gradio.app)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Search-4A154B?style=for-the-badge)](https://www.trychroma.com)

---

**FixIT AI** is a Retrieval-Augmented Generation (RAG) system that helps IT teams resolve incidents faster by searching through historical incidents using semantic similarity and generating AI-powered fix suggestions — all through a sleek, dark-themed dashboard.

> *"An engineer reports a payment timeout. FixIT AI instantly finds 3 similar past incidents, shows their resolutions ranked by confidence, and generates a step-by-step fix — all in under 5 seconds."*

</div>

---

## 🎯 The Problem

| Pain Point | Impact |
|---|---|
| Engineers waste **30–60 minutes** searching through Jira/ServiceNow for similar past incidents | Increased MTTR (Mean Time To Resolution) |
| Knowledge is trapped in individual engineers' heads | New team members struggle with recurring issues |
| The same incidents keep recurring without permanent fixes | Wasted engineering hours on preventable problems |
| No easy way to learn from past resolutions | Organizational knowledge is lost over time |

## 💡 The Solution

FixIT AI turns your incident history into a **searchable, intelligent knowledge base** that:

1. **Finds** similar past incidents using vector-based semantic search — not just keyword matching
2. **Suggests** AI-generated fixes by analyzing patterns across related resolutions
3. **Learns** from user feedback — every helpful fix gets saved back, making future suggestions smarter
4. **Alerts** teams about recurring patterns and production-environment risks in real time

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        GRADIO UI (Port 7860)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐    │
│  │ 🔍 Report    │  │ ⚙️  Admin    │  │ 📜 Incident        │    │
│  │  Incident    │  │  Panel       │  │  History           │    │
│  └──────┬───────┘  └──────┬───────┘  └────────┬───────────┘    │
│         └─────────────────┼────────────────────┘               │
│                           │  httpx (sync HTTP)                  │
└───────────────────────────┼─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND (Port 8000)                  │
│                                                                 │
│  ┌──────────┐  ┌───────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ main.py  │  │ search.py │  │  llm.py  │  │  ingest.py   │  │
│  │ 7 REST   │  │ Semantic  │  │ GPT-4o   │  │ CSV + Single │  │
│  │ Routes   │  │ Search +  │  │ -mini    │  │  Incident    │  │
│  │          │  │ Scoring   │  │ Suggest  │  │  Ingestion   │  │
│  └────┬─────┘  └─────┬─────┘  └────┬─────┘  └──────┬───────┘  │
└───────┼──────────────┼──────────────┼───────────────┼───────────┘
        │              │              │               │
        ▼              ▼              ▼               ▼
┌──────────────┐  ┌──────────────┐  ┌───────────────────────────┐
│   SQLite     │  │  ChromaDB    │  │       OpenAI API          │
│ incidents.db │  │ (Persistent) │  │  text-embedding-3-small   │
│ - incidents  │  │ - Vectors    │  │  gpt-4o-mini              │
│ - feedback   │  │ - Metadata   │  │                           │
└──────────────┘  └──────────────┘  └───────────────────────────┘
```

### How a Single Search Works — End to End

```
User fills in: Application Name + Failed Step + Description
        │
        ▼
  ┌──────────────────┐
  │  Embed query via  │  ←── OpenAI text-embedding-3-small (1536-dim)
  │  text-embedding   │
  └────────┬─────────┘
           ▼
  ┌──────────────────┐
  │  ChromaDB cosine  │  ←── Returns top 5 nearest incident vectors
  │  similarity search│
  └────────┬─────────┘
           ▼
  ┌──────────────────┐
  │  Smart Scoring    │  ←── (similarity × 0.7) + (usage_count × 0.3)
  │  + Filtering      │      Resolved incidents ranked first
  └────────┬─────────┘
           ▼
  ┌──────────────────┐
  │  GPT-4o-mini      │  ←── Synthesizes fix from top 3 similar incidents
  │  RAG Suggestion   │      3–5 bullets, under 5 seconds
  └────────┬─────────┘
           ▼
  Top 3 result cards + AI fix suggestion + smart alerts
```

---

## ✨ Features

### 🔍 Semantic Incident Search
- **Vector-based similarity** — finds related incidents even when the wording is completely different ("DB timeout" matches "database connection pool exhausted")
- **Confidence badges**: 🟢 High (>85%), 🟡 Medium (60–85%), 🔴 Low (<60%)
- **Hybrid ranking** — similarity score (70%) blended with a community usage signal (30%)
- Prefers **Resolved** incidents for cleaner, actionable results

### 🤖 AI-Powered Fix Suggestions (RAG)
- Powered by **GPT-4o-mini** with full context from the top 3 similar incidents
- Concise **3–5 bullet point format**: likely cause → numbered fix steps → prevention tip
- Responses arrive in **3–5 seconds** thanks to prompt optimization and token limits
- Context fields are truncated to 150 characters each to keep prompts fast and focused

### 🔄 Self-Learning Feedback Loop
- **👍/👎 buttons** on every result card AND on the AI suggestion box
- When a user clicks **👍 Helpful** → the incident is **automatically saved** to the database as a new resolved incident (`USR-XXXXXX` ID) with the AI suggestion as its resolution
- The system **gets smarter with every search** — validated fixes become future search results
- Usage counts influence ranking — frequently helpful incidents surface higher over time

### ⚠️ Proactive Smart Alerts
- **Recurring pattern detection** — flags the same app + failed step failing 3+ times, signalling a need for a permanent fix
- **Missing resolution warnings** — highlights escalation-worthy tickets with no resolution notes
- **Production badges** — 🔴 PRODUCTION INCIDENT visual tag on every prod-environment result

### 📊 Analytics Dashboard (Admin)
- **Top 5 applications** by incident count — interactive Plotly bar chart
- **Resolved vs. Unresolved** ratio — pie chart with percentage labels
- **Top failed steps** — bar chart with red colour scale
- All charts use a consistent dark Plotly theme

### ⚙️ Full Admin Panel
- Browsable, scrollable **incident data table** with all fields
- **Add new incidents** via form (all fields, no code required)
- **Update resolutions** for existing incidents with one click
- Analytics load on demand — no page refresh needed

### 📜 Incident History Browser
- **Full-text keyword search** across IDs, descriptions, and resolutions
- **Filter by application** dropdown
- **Color-coded status** rows — green for Resolved, red for Unresolved
- HTML table with production environment badges

---

## 📁 Project Structure

```
resolveiq/
│
├── backend/                     # All server-side logic
│   ├── __init__.py
│   ├── main.py                  # FastAPI app — 7 REST routes + startup ingestion
│   ├── database.py              # SQLite CRUD helpers, analytics queries, WAL mode
│   ├── ingest.py                # Bulk CSV ingestion + single-incident ingestion
│   ├── search.py                # Vector search, hybrid scoring, alerts, confidence labels
│   └── llm.py                   # Prompt engineering, GPT-4o-mini RAG suggestion
│
├── ui/
│   ├── __init__.py
│   └── app.py                   # Gradio 3-tab dashboard (Report | Admin | History)
│
├── data/
│   └── incidents.csv            # Seed dataset — 122 real-world IT incidents
│
├── db/                          # Auto-created at runtime (gitignored)
│   ├── incidents.db             # SQLite — incidents + feedback tables
│   └── chroma/                  # ChromaDB persistent vector store
│
├── .env                         # OPENAI_API_KEY (gitignored)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Technology | Why |
|---|---|---|
| **Frontend** | Gradio 6.10 + Custom CSS | 3-tab dark dashboard, no JavaScript needed |
| **Backend** | FastAPI + Uvicorn | Async REST API, auto-docs at `/docs` |
| **Vector DB** | ChromaDB (cosine space) | Persistent semantic vector search |
| **Relational DB** | SQLite (WAL mode) | Incident metadata, feedback, analytics |
| **Embeddings** | OpenAI `text-embedding-3-small` | 1536-dim vectors, fast and cheap |
| **LLM** | OpenAI `gpt-4o-mini` | RAG-based fix synthesis, low latency |
| **HTTP Client** | httpx (sync) | Gradio-compatible requests to FastAPI |
| **Visualization** | Plotly | Interactive dark-themed analytics charts |
| **Data** | Pandas | CSV ingestion and DataFrame filtering |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- An OpenAI API key — [get one here](https://platform.openai.com/api-keys)

### 1. Install Dependencies

```bash
cd resolveiq
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the `resolveiq/` folder:

```env
OPENAI_API_KEY=sk-your-key-here
```

### 3. Add Your Incident Data

Place your CSV at `data/incidents.csv`. Required columns:

| Column | Required | Example |
|---|---|---|
| `incident_id` | ✅ | `INC001` |
| `application_name` | ✅ | `PaymentGateway` |
| `failed_step` | ✅ | `Job Processing` |
| `issue_description` | ✅ | `Batch job failed with DB timeout` |
| `environment` | ✅ | `prod` |
| `incident_date` | ✅ | `2024-01-05` |
| `resolution_notes` | ❌ | `Increased connection pool size` |
| `resolution_status` | ❌ | `Resolved` |

### 4. Start the Backend

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

On first run, FixIT AI will automatically embed all incidents and populate both databases. Subsequent starts skip this and load instantly.

### 5. Start the UI (new terminal)

```bash
python -m ui.app
```

### 6. Open the Dashboard

Go to **http://127.0.0.1:7860** — and start resolving incidents.

---

## 📡 API Reference

Interactive docs: **http://127.0.0.1:8000/docs**

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/search` | Semantic search + AI suggestion |
| `POST` | `/incidents` | Add new incident (auto-embeds) |
| `GET` | `/incidents` | List all incidents |
| `PUT` | `/incidents/{id}/resolution` | Update resolution |
| `GET` | `/analytics` | Top apps, steps, resolution stats |
| `POST` | `/feedback` | Submit feedback; auto-ingests on 👍 |

**Example search:**

```bash
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "application_name": "PaymentGateway",
    "failed_step": "Job Processing",
    "description": "Batch job failed at midnight with DB connection timeout"
  }'
```

---

## 🔑 What Makes FixIT AI Unique

### Self-Learning — It Gets Smarter Every Day

```
Engineer searches → Gets AI suggestion → Clicks 👍 Helpful
                                               │
                                               ▼
                               System auto-saves as new resolved incident
                               with AI suggestion as its resolution notes
                                               │
                                               ▼
                         Next engineer with the same issue
                         now gets a human-validated result at the top
```

No curator. No manual data entry. The knowledge base grows itself.

### Hybrid Scoring — Wisdom of the Team, Not Just Vectors

```
Final Score = (Semantic Similarity × 0.7) + (Community Usage × 0.3)
```

An incident that 10 engineers found helpful outranks a slightly more similar one that nobody used. The system learns what actually works, not just what looks similar on paper.

### RAG Synthesis — Custom Fix, Not a Copy-Paste

The LLM doesn't just show you the most similar old incident. It **reads** the top 3 matches and writes a **new fix** specifically for your situation, combining the best patterns from each. It's like having a senior engineer on call 24/7.

### Proactive Intelligence — Alerts You Didn't Ask For

While returning your search results, FixIT AI silently checks:
- Has this app + step combo failed 3+ times? → flag for a permanent fix
- Does any result have no resolution? → escalate warning
- Is any result from production? → red PRODUCTION badge

---

## ⚡ Performance

| What | How |
|---|---|
| LLM response in 3–5s | `max_tokens=300`, `temperature=0.2`, 150-char field truncation |
| No cold-start delay | ChromaDB is persistent — vectors survive restarts |
| Fast analytics queries | SQLite with indexed GROUP BY aggregations |
| Efficient ingestion | Batch embedding (50 at a time) with upsert deduplication |
| Concurrent reads | SQLite WAL mode for simultaneous UI + API access |

---

## 📄 License

Built for the **HCL Hackathon 2026**.

---

<div align="center">

**Built with ❤️ by the FixIT AI Team**

*Turning incident chaos into resolution confidence.*

</div>
