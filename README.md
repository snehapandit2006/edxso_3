# InterAI â€” AI-Powered Mock Interview Platform

InterAI is a real-time AI mock interview agent powered by **Google's Gemini Live API**. It conducts natural, voice-and-video interviews tailored to a candidate's job description and resume, evaluates technical and soft skills in real-time, and generates structured performance reports.

**Category:** Live Agents

## The Problem

Preparing for interviews is stressful and inefficient. Candidates lack access to realistic, personalized mock interviews that adapt in real-time. Traditional prep tools are static â€” they can't see you, hear your tone, or respond to your body language.

## The Solution

InterAI creates a live AI interviewer ("Mira") that:
- **Sees** your video feed and analyzes body language and confidence in real-time
- **Hears** your spoken answers with natural turn-taking and barge-in support
- **Speaks** back with a natural voice, asking follow-up questions adapted to your responses
- **Evaluates** you against the actual job description and your resume
- **Generates** a structured scorecard report with actionable feedback

## Architecture

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚                        Browser (SPA)                            â”‚
â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚
â”‚  â”‚ Media    â”‚  â”‚ WebSocketâ”‚  â”‚ Voice     â”‚  â”‚ Audio        â”‚  â”‚
â”‚  â”‚ Capture  â”‚  â”‚ Client   â”‚  â”‚ Activity  â”‚  â”‚ Player       â”‚  â”‚
â”‚  â”‚ (A/V)    â”‚  â”‚          â”‚  â”‚ Detection â”‚  â”‚ (PCM)        â”‚  â”‚
â”‚  â””â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚
â”‚       â”‚              â”‚                                          â”‚
â”‚       â”‚   Audio/Videoâ”‚frames + JSON control messages            â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
        â”‚              â”‚
        â”‚   WebSocket  â”‚  REST API
        â”‚   (wss://)   â”‚  (https://)
        â–¼              â–¼
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚                  FastAPI Backend (Cloud Run)                     â”‚
â”‚                                                                 â”‚
â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚
â”‚  â”‚ Routers                                                   â”‚  â”‚
â”‚  â”‚  /api/parse-jd â”€â”€ JD + Resume parsing (parallel)         â”‚  â”‚
â”‚  â”‚  /ws/interview â”€â”€ Live interview WebSocket                â”‚  â”‚
â”‚  â”‚  /api/report â”€â”€â”€â”€ Report generation                       â”‚  â”‚
â”‚  â”‚  /api/profile â”€â”€â”€ Candidate profiles                      â”‚  â”‚
â”‚  â”‚  /api/history â”€â”€â”€ Interview history                       â”‚  â”‚
â”‚  â”‚  /api/analytics â”€ Performance analytics                   â”‚  â”‚
â”‚  â”‚  /api/questions â”€ Question preview                        â”‚  â”‚
â”‚  â”‚  /api/share â”€â”€â”€â”€â”€ Report sharing                          â”‚  â”‚
â”‚  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚
â”‚                                                                 â”‚
â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”‚
â”‚  â”‚ Services                                                  â”‚  â”‚
â”‚  â”‚                                                           â”‚  â”‚
â”‚  â”‚  GeminiLiveSession â”€â”€â”€ Real-time audio/video streaming    â”‚  â”‚
â”‚  â”‚    â”œâ”€â”€ Bidirectional WebSocket to Gemini Live API         â”‚  â”‚
â”‚  â”‚    â”œâ”€â”€ Silence watchdog (auto turn-complete)              â”‚  â”‚
â”‚  â”‚    â”œâ”€â”€ Input/output audio transcription                   â”‚  â”‚
â”‚  â”‚    â””â”€â”€ Summary accumulation for report                    â”‚  â”‚
â”‚  â”‚                                                           â”‚  â”‚
â”‚  â”‚  JD Service â”€â”€â”€â”€â”€â”€â”€â”€ Structured job description parsing   â”‚  â”‚
â”‚  â”‚  Resume Service â”€â”€â”€â”€ Resume extraction & analysis         â”‚  â”‚
â”‚  â”‚  Prompt Builder â”€â”€â”€â”€ 3-state interviewer persona builder  â”‚  â”‚
â”‚  â”‚  Report Service â”€â”€â”€â”€ Gemini Chat â†’ scored report â†’ GCS   â”‚  â”‚
â”‚  â”‚  Confidence Service â”€ Real-time confidence analysis       â”‚  â”‚
â”‚  â”‚  Skill Gap Service â”€â”€ Skill gap identification            â”‚  â”‚
â”‚  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â”‚
â”‚                                                                 â”‚
â”‚  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”‚
â”‚  â”‚ SQLite DB   â”‚  â”‚ Local /reports/  â”‚  â”‚ LangChain +        â”‚ â”‚
â”‚  â”‚ (profiles,  â”‚  â”‚ (fallback)       â”‚  â”‚ langchain-google-  â”‚ â”‚
â”‚  â”‚  history)   â”‚  â”‚                  â”‚  â”‚ genai              â”‚ â”‚
â”‚  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
                             â”‚
              â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
              â”‚              â”‚                  â”‚
              â–¼              â–¼                  â–¼
   â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
   â”‚ Gemini Live  â”‚  â”‚ Gemini Chat â”‚  â”‚ Google Cloud      â”‚
   â”‚ API          â”‚  â”‚ API         â”‚  â”‚ Storage (GCS)     â”‚
   â”‚              â”‚  â”‚             â”‚  â”‚                   â”‚
   â”‚ Model:       â”‚  â”‚ Model:      â”‚  â”‚ Bucket:           â”‚
   â”‚ gemini-2.5-  â”‚  â”‚ gemini-3-   â”‚  â”‚ interai-reports   â”‚
   â”‚ flash-native â”‚  â”‚ flash-      â”‚  â”‚                   â”‚
   â”‚ -audio-      â”‚  â”‚ preview     â”‚  â”‚ Stores interview  â”‚
   â”‚ preview      â”‚  â”‚             â”‚  â”‚ reports as JSON   â”‚
   â”‚              â”‚  â”‚ Structured  â”‚  â”‚                   â”‚
   â”‚ Real-time    â”‚  â”‚ report      â”‚  â”‚                   â”‚
   â”‚ audio/video  â”‚  â”‚ generation  â”‚  â”‚                   â”‚
   â”‚ streaming    â”‚  â”‚             â”‚  â”‚                   â”‚
   â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜  â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### Data Flow

1. **Setup:** User uploads JD + resume â†’ `POST /api/parse-jd` â†’ parallel JD/resume extraction via Gemini â†’ system prompt built with "Mira" interviewer persona
2. **Interview:** WebSocket `/ws/interview` â†’ `GeminiLiveSession` created â†’ bidirectional audio/video streaming between browser and Gemini Live API with real-time transcription
3. **Report:** Interview ends â†’ `POST /api/report` â†’ Gemini Chat structures the accumulated summary into a scored report â†’ saved to GCS (or local fallback)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python 3.12), Uvicorn, WebSockets |
| AI/LLM | Google GenAI SDK (`google-genai`), Gemini Live API, Gemini Chat API |
| Structured Output | LangChain + `langchain-google-genai` |
| Frontend | Vanilla HTML/CSS/JS (single-page app) |
| Database | SQLite with SQLAlchemy async ORM |
| Storage | Google Cloud Storage (`google-cloud-storage`) with local fallback |
| Config | Pydantic Settings + `.env` |

## Google Cloud Services Used

- **Gemini Live API** â€” Real-time bidirectional audio/video streaming for the interview
- **Gemini Chat API** â€” Structured JD/resume parsing and report generation
- **Google Cloud Storage** â€” Persistent storage for interview reports
- **Google Cloud Run** â€” Container hosting for the backend

## Prerequisites

- Python 3.12+
- A [Google Cloud account](https://cloud.google.com/free) with billing enabled
- A **Gemini API key** (from [Google AI Studio](https://aistudio.google.com/apikey))
- (Optional) A GCS bucket for report storage
- (Optional) [Google Cloud CLI (`gcloud`)](https://cloud.google.com/sdk/docs/install) for Cloud Run deployment

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/interai.git
cd interai
```

### 2. Create a virtual environment

```bash
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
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
GEMINI_LIVE_MODEL=gemini-2.5-flash-native-audio-preview-12-2025
GEMINI_CHAT_MODEL=gemini-3-flash-preview
```

### 5. Run the development server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Open [http://localhost:8080](http://localhost:8080) in your browser.

## Docker

### Build and run locally

```bash
docker build -t interai .
docker run -p 8080:8080 \
  -e GOOGLE_API_KEY=your-gemini-api-key \
  -e GCS_ENABLED=false \
  interai
```

## Deploy to Google Cloud Run

### Automated Deployment (Recommended)

A single script handles everything â€” enables APIs, creates the GCS bucket, builds the container, and deploys to Cloud Run:

```bash
gcloud auth login
./deploy.sh
```

You can customize the deployment via environment variables:

```bash
GCP_PROJECT_ID=my-project GCP_REGION=us-east1 ./deploy.sh
```

| Variable | Default | Description |
|----------|---------|-------------|
| `GCP_PROJECT_ID` | `geminiliveagentchallenge` | Google Cloud project ID |
| `GCP_REGION` | `us-central1` | Cloud Run region |
| `CLOUD_RUN_SERVICE` | `interai` | Cloud Run service name |
| `CLOUD_RUN_MEMORY` | `512Mi` | Memory allocation |
| `CLOUD_RUN_TIMEOUT` | `300` | Request timeout (seconds) |
| `GCS_BUCKET_NAME` | `interai-reports` | GCS bucket for reports |

### Manual Deployment

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Enable APIs
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com storage.googleapis.com

# Build container
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/interai

# Deploy
gcloud run deploy interai \
  --image gcr.io/YOUR_PROJECT_ID/interai \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_API_KEY=your-gemini-api-key,GCS_ENABLED=true,GCS_BUCKET_NAME=interai-reports" \
  --memory 512Mi \
  --timeout 300

# (Optional) Create GCS bucket
gsutil mb -l us-central1 gs://interai-reports
```

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | Yes | â€” | Gemini API key |
| `GCS_ENABLED` | No | `false` | Enable Google Cloud Storage for reports |
| `GCS_BUCKET_NAME` | No | `interai-reports` | GCS bucket name |
| `GOOGLE_APPLICATION_CREDENTIALS` | No | â€” | Path to GCS service account JSON |
| `GEMINI_LIVE_MODEL` | No | `gemini-2.5-flash-native-audio-preview-12-2025` | Gemini Live API model |
| `GEMINI_CHAT_MODEL` | No | `gemini-3-flash-preview` | Gemini Chat API model |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///./interai.db` | Database connection string |
| `RATE_LIMIT_PER_MINUTE` | No | `30` | API rate limit |
| `DEFAULT_INTERVIEW_DURATION` | No | `30` | Interview duration in minutes |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/parse-jd` | Parse job description + resume, build system prompt |
| `POST` | `/api/report` | Generate structured interview report |
| `POST` | `/api/extract-text` | Extract text from uploaded files (PDF, TXT) |
| `WS` | `/ws/interview` | Live interview WebSocket (audio/video/text) |
| `GET/POST` | `/api/profile` | Candidate profile management |
| `GET` | `/api/history` | Interview history |
| `GET` | `/api/analytics` | Performance analytics |
| `GET` | `/api/questions` | Question preview |
| `POST` | `/api/share` | Generate shareable report links |

## Project Structure

```
interai/
â”œâ”€â”€ app/
â”‚   â”œâ”€â”€ main.py                 # FastAPI app, startup checks, static serving
â”‚   â”œâ”€â”€ config.py               # Pydantic settings from .env
â”‚   â”œâ”€â”€ database.py             # SQLAlchemy async setup
â”‚   â”œâ”€â”€ models/
â”‚   â”‚   â”œâ”€â”€ schemas.py          # Pydantic request/response models
â”‚   â”‚   â””â”€â”€ db_models.py        # SQLAlchemy ORM models
â”‚   â”œâ”€â”€ routers/
â”‚   â”‚   â”œâ”€â”€ interview.py        # WebSocket interview handler
â”‚   â”‚   â”œâ”€â”€ jd_parser.py        # JD + resume parsing
â”‚   â”‚   â”œâ”€â”€ report.py           # Report generation
â”‚   â”‚   â”œâ”€â”€ profile.py          # Candidate profiles
â”‚   â”‚   â”œâ”€â”€ history.py          # Interview history
â”‚   â”‚   â”œâ”€â”€ analytics.py        # Analytics dashboard
â”‚   â”‚   â”œâ”€â”€ questions.py        # Question preview
â”‚   â”‚   â””â”€â”€ share.py            # Report sharing
â”‚   â””â”€â”€ services/
â”‚       â”œâ”€â”€ gemini_live.py      # Gemini Live API session management
â”‚       â”œâ”€â”€ llm.py              # Centralized LLM initialization
â”‚       â”œâ”€â”€ jd_service.py       # Job description extraction
â”‚       â”œâ”€â”€ resume_service.py   # Resume parsing
â”‚       â”œâ”€â”€ prompt_builder.py   # Interviewer persona prompt builder
â”‚       â”œâ”€â”€ report_service.py   # Report generation + GCS storage
â”‚       â”œâ”€â”€ confidence_service.py # Real-time confidence analysis
â”‚       â”œâ”€â”€ question_service.py # Question generation
â”‚       â””â”€â”€ skill_gap_service.py # Skill gap identification
â”œâ”€â”€ static/
â”‚   â”œâ”€â”€ index.html              # Single-page app entry point
â”‚   â”œâ”€â”€ css/
â”‚   â””â”€â”€ js/                     # Modular frontend (21 JS files)
â”œâ”€â”€ Dockerfile
â”œâ”€â”€ requirements.txt
â””â”€â”€ .env                        # Environment variables (not committed)
```

## Third-Party Libraries

- [FastAPI](https://fastapi.tiangolo.com/) â€” Web framework (MIT)
- [Google GenAI SDK](https://pypi.org/project/google-genai/) â€” Gemini API client
- [LangChain](https://python.langchain.com/) + [langchain-google-genai](https://pypi.org/project/langchain-google-genai/) â€” Structured LLM output
- [google-cloud-storage](https://pypi.org/project/google-cloud-storage/) â€” GCS client
- [SQLAlchemy](https://www.sqlalchemy.org/) â€” Async ORM
- [PyPDF2](https://pypi.org/project/PyPDF2/) â€” PDF text extraction
- [SlowAPI](https://pypi.org/project/slowapi/) â€” Rate limiting

## License

This project was created for the [Gemini Live Agent Challenge](https://geminiliveagentchallenge.devpost.com/) hackathon.

