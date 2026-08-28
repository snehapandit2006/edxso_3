# Intervia — AI-Powered Adaptive Interview Accelerator

🚀 **Live Application**: [https://intervia-j1wh.onrender.com](https://intervia-j1wh.onrender.com)  
🎬 **Demo Video**: [Watch Video Walkthrough](https://drive.google.com/file/d/15arKkCwYsq_9o-Khxctw2ccyT8cw67oR/view?usp=sharing)

**Intervia** is a real-time AI mock interview platform powered by **Google's Gemini Live API**. It conducts natural, voice-and-video-enabled interviews tailored to a candidate's job description and resume, adapts dynamically across three interview levels, and generates a structured performance report with actionable readiness feedback.

## The Problem

Preparing for technical interviews is stressful and inefficient. Candidates lack access to realistic, adaptive mock interviews that respond to their actual skill level and resume. Traditional prep tools are static — they can't evaluate your depth, challenge your inconsistencies, or tell you exactly where you need to improve.

## The Solution

Intervia creates a live AI interviewer, **Mira**, that:
- **Analyzes** your Job Description and Resume to build a tailored interview plan
- **Conducts** a 3-level adaptive interview (Screening → Competency → Deep Dive)
- **Hears** your spoken answers with natural turn-taking and barge-in support
- **Speaks** back with a natural voice, dynamically adjusting question difficulty in real-time
- **Evaluates** every answer across 7 rubric dimensions (correctness, depth, reasoning, communication, confidence, evidence, relevance)
- **Generates** a comprehensive scorecard with a Readiness Assessment, Competency Scores, and Preparation Gaps

---

## 3-Level Adaptive Interview Engine

| Level | Name | Focus |
|-------|------|-------|
| Level 1 | Screening | Motivation, background overview, culture fit |
| Level 2 | Competency | Technical depth, STAR scenarios, domain knowledge |
| Level 3 | Deep Dive | Resume claim verification, system design, live counter-questioning |

The engine dynamically transitions between levels and scales question difficulty (`easy → medium → hard → expert`) based on real-time turn-level performance.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        Browser (SPA)                             │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────────┐   │
│  │ JD/Resume│  │WebSocket │  │ Voice     │  │ Audio        │   │
│  │ Wizard   │  │ Client   │  │ Activity  │  │ Player       │   │
│  │ (Step UI)│  │          │  │ Detection │  │ (PCM)        │   │
│  └────┬─────┘  └────┬─────┘  └───────────┘  └──────────────┘   │
│       │              │                                            │
│       │   Audio/Video frames + JSON control messages             │
└───────┼──────────────┼───────────────────────────────────────────┘
        │              │
        │   WebSocket  │  REST API
        │   (wss://)   │  (https://)
        ▼              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  FastAPI Backend                                  │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐     │
│  │ Routers                                                │     │
│  │  /api/analyze   ── JD + Resume parsing & Job Fit      │     │
│  │  /ws/interview  ── Live interview WebSocket            │     │
│  │  /api/report    ── Comprehensive report generation     │     │
│  │  /api/history   ── Longitudinal history & comparison   │     │
│  │  /api/profile   ── Candidate profile management        │     │
│  │  /api/analytics ── Performance analytics               │     │
│  │  /api/questions ── Question preview                    │     │
│  │  /api/share     ── Report sharing                      │     │
│  └────────────────────────────────────────────────────────┘     │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐     │
│  │ Services                                               │     │
│  │  GeminiLiveSession ── Real-time audio/video streaming  │     │
│  │  JD Service        ── Structured job description parse │     │
│  │  Resume Service    ── Resume extraction & analysis     │     │
│  │  Job Fit Engine    ── Multi-dimension fit scoring      │     │
│  │  Interview Planner ── 3-level plan generator           │     │
│  │  Adaptive Engine   ── State machine & turn evaluator   │     │
│  │  Prompt Builder    ── Mira persona system prompt       │     │
│  │  Readiness Service ── 4-tier readiness classifier      │     │
│  │  Report Service    ── Scorecard → local/GCS storage    │     │
│  │  Longitudinal Svc  ── Multi-session progress tracking  │     │
│  └────────────────────────────────────────────────────────┘     │
│                                                                  │
│  ┌─────────────┐  ┌─────────────────┐  ┌───────────────────┐   │
│  │ SQLite DB   │  │ Local /reports/ │  │ LangChain +       │   │
│  │ (interviews,│  │ (fallback)      │  │ langchain-google- │   │
│  │  turns, etc)│  │                 │  │ genai             │   │
│  └─────────────┘  └────────┬────────┘  └───────────────────┘   │
└───────────────────────────┼──────────────────────────────────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
          ▼                  ▼                  ▼
┌──────────────┐   ┌──────────────┐   ┌─────────────────┐
│ Gemini Live  │   │ Gemini Chat  │   │ Google Cloud    │
│ API          │   │ API          │   │ Storage (GCS)   │
│              │   │              │   │                 │
│ Real-time    │   │ Structured   │   │ Stores reports  │
│ audio/video  │   │ report &     │   │ as JSON         │
│ streaming    │   │ analysis     │   │                 │
└──────────────┘   └──────────────┘   └─────────────────┘
```

### Data Flow

1. **Intake:** User pastes JD + Resume → `POST /api/analyze` → parallel JD/resume extraction via Gemini → Job Fit Score + 3-Level Interview Plan generated
2. **Interview:** WebSocket `/ws/interview` → `GeminiLiveSession` created → bidirectional audio/video streaming with real-time turn evaluation and adaptive state transitions
3. **Report:** Interview ends → `POST /api/report` → Readiness Assessment, Competency Scorecard, Turn-Level Feedback, and Preparation Gaps generated → saved locally (or GCS)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python 3.12+), Uvicorn, WebSockets |
| AI / LLM | Google GenAI SDK (`google-genai`), Gemini Live API, Gemini Chat API |
| Structured Output | LangChain + `langchain-google-genai` with Pydantic schema enforcement |
| Frontend | Vanilla HTML/CSS/JS (single-page step wizard) |
| Database | SQLite with SQLAlchemy async ORM |
| Storage | Google Cloud Storage (`google-cloud-storage`) with local fallback |
| Config | Pydantic Settings + `.env` |

---

## Google Cloud Services Used

- **Gemini Live API** — Real-time bidirectional audio/video streaming for the interview
- **Gemini Chat API** — Structured JD/resume parsing, Job Fit scoring, and report generation
- **Google Cloud Storage** — Persistent storage for interview reports (optional)

---

## Prerequisites

- Python 3.12+
- A **Gemini API key** (from [Google AI Studio](https://aistudio.google.com/apikey))
- (Optional) A GCS bucket for report storage

---

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/snehapandit2006/edxso_3.git
cd edxso_3
```

### 2. Create a virtual environment

```bash
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your-gemini-api-key

# Optional: Google Cloud Storage for reports
GCS_ENABLED=false
GCS_BUCKET_NAME=interai-reports
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Optional: Model overrides
GEMINI_LIVE_MODEL=gemini-2.5-flash-native-audio-latest
GEMINI_CHAT_MODEL=gemini-2.5-flash
```

> **Note:** The app runs fully without a `GOOGLE_API_KEY` in demo/fallback mode — Mira will greet you and respond with text prompts so you can explore the full UI and report flow.

### 5. Run the development server

```bash
uvicorn app.main:app --reload --port 8000
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

### 6. Run automated tests

```bash
pytest
```

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | No* | — | Gemini API key (*app has fallback mode without it) |
| `GCS_ENABLED` | No | `false` | Enable Google Cloud Storage for reports |
| `GCS_BUCKET_NAME` | No | `interai-reports` | GCS bucket name |
| `GOOGLE_APPLICATION_CREDENTIALS` | No | — | Path to GCS service account JSON |
| `GEMINI_LIVE_MODEL` | No | `gemini-2.5-flash-native-audio-latest` | Gemini Live API model |
| `GEMINI_CHAT_MODEL` | No | `gemini-2.5-flash` | Gemini Chat API model |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///./interai.db` | Database connection string |
| `RATE_LIMIT_PER_MINUTE` | No | `30` | API rate limit |
| `DEFAULT_INTERVIEW_DURATION` | No | `30` | Interview duration in minutes |

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/analyze` | Parse JD + Resume, compute Job Fit, generate 3-Level Interview Plan |
| `POST` | `/api/report` | Generate comprehensive interview report with readiness assessment |
| `POST` | `/api/extract-text` | Extract text from uploaded files (PDF, TXT) |
| `WS` | `/ws/interview` | Live interview WebSocket (audio/video/text + adaptive state) |
| `GET/POST` | `/api/profile` | Candidate profile management |
| `GET` | `/api/history` | Longitudinal interview history & progress comparison |
| `GET` | `/api/analytics` | Performance analytics dashboard |
| `GET` | `/api/questions` | Question preview |
| `POST` | `/api/share` | Generate shareable report links |

---

## Project Structure

```
intervia/
├── app/
│   ├── main.py                  # FastAPI app, startup, static serving
│   ├── config.py                # Pydantic settings from .env
│   ├── database.py              # SQLAlchemy async setup
│   ├── models/
│   │   ├── schemas.py           # Pydantic request/response models
│   │   └── db_models.py         # SQLAlchemy ORM models
│   ├── routers/
│   │   ├── interview.py         # WebSocket interview handler
│   │   ├── jd_parser.py         # JD + resume parsing
│   │   ├── report.py            # Report generation
│   │   ├── profile.py           # Candidate profiles
│   │   ├── history.py           # Interview history
│   │   ├── analytics.py         # Analytics dashboard
│   │   ├── questions.py         # Question preview
│   │   └── share.py             # Report sharing
│   └── services/
│       ├── gemini_live.py       # Gemini Live API session management
│       ├── llm.py               # Centralized LLM initialization
│       ├── jd_service.py        # Job description extraction
│       ├── resume_service.py    # Resume parsing
│       ├── job_fit_service.py   # Multi-dimension job fit scoring
│       ├── interview_planner.py # 3-level interview plan generator
│       ├── adaptive_engine.py   # State machine & turn evaluator
│       ├── prompt_builder.py    # Mira persona system prompt builder
│       ├── readiness_service.py # 4-tier readiness classifier & gap analysis
│       ├── report_service.py    # Report generation + storage
│       ├── longitudinal_service.py # Multi-session progress tracking
│       ├── confidence_service.py   # Real-time confidence analysis
│       ├── question_service.py     # Question generation
│       └── skill_gap_service.py   # Skill gap identification
├── static/
│   ├── index.html               # Single-page app entry point
│   ├── css/                     # Stylesheets
│   └── js/                      # Modular frontend (21 JS files)
├── tests/
│   └── test_adaptive_engine.py  # Automated test suite (5 tests)
├── docs/
│   ├── ASSIGNMENT_IMPLEMENTATION_MATRIX.md
│   ├── ARCHITECTURE_MIGRATION_PLAN.md
│   └── IMPLEMENTATION_STATUS.md
├── requirements.txt
├── pytest.ini
└── .env                         # Environment variables (not committed)
```

---

## Third-Party Libraries

- [FastAPI](https://fastapi.tiangolo.com/) — Web framework (MIT)
- [Google GenAI SDK](https://pypi.org/project/google-genai/) — Gemini API client
- [LangChain](https://python.langchain.com/) + [langchain-google-genai](https://pypi.org/project/langchain-google-genai/) — Structured LLM output
- [google-cloud-storage](https://pypi.org/project/google-cloud-storage/) — GCS client (optional)
- [SQLAlchemy](https://www.sqlalchemy.org/) — Async ORM
- [PyPDF2](https://pypi.org/project/PyPDF2/) — PDF text extraction
- [SlowAPI](https://pypi.org/project/slowapi/) — Rate limiting

---

## License

This project is built for the **AI Product Engineer Intern — Interview Accelerator Challenge (Assignment-3)**.
