# Assignment-3 Implementation Matrix

This matrix maps every requirement from **AI Product Engineer Intern — Interview Accelerator Challenge (Assignment-3)** against the base `InterVU-AI` application and the 4 reference repositories:
1. `REFERENCES/DeepInterview`
2. `REFERENCES/ai-interview-simulator`
3. `REFERENCES/interview-memory-agent`
4. `REFERENCES/julius_ai`

---

## Detailed Requirement Mapping Matrix

| # | Requirement | Current InterVU Implementation | Best Reference Implementation | Exact Files / Classes / Functions Involved | What Can Be Reused | What Must Be Added | What Must Be Modified | Dependencies | Risks | Priority |
|---|-------------|--------------------------------|-------------------------------|-------------------------------------------|--------------------|-------------------|----------------------|--------------|-------|----------|
| 1 | **Input: JD + Resume (Paste/Upload)** | Handled via `POST /api/analyze` supporting PDF upload and text paste. | `REFERENCES/julius_ai` & `ai-interview-simulator` | `app/routers/jd_parser.py:parse_jd`, `app/services/jd_service.py:parse_job_description`, `app/services/resume_service.py:parse_resume` | FastAPI multipart parsing, `PyPDF2` text extraction | Validation for empty/corrupt files | Standardize API payload to return unified JSON response | `PyPDF2`, `python-multipart` | Large PDF upload timeouts | P0 |
| 2 | **Step 1 — Understand Role (Role Analysis)** | Extracts title, required/preferred skills, competencies, responsibilities, keywords. | `REFERENCES/ai-interview-simulator` (role parsing) | `app/services/jd_service.py:parse_job_description`, `app/models/schemas.py:RoleAnalysis` | `RoleAnalysis` Pydantic model with default fallbacks | Keyword frequency counter fallback | Deepen technical competency breakdown | `pydantic`, `google-genai` | LLM JSON format deviation | P0 |
| 3 | **Step 2 — Candidate & Job Fit Analysis** | Computes 0-100% fit score, matched vs. missing skills, resume claims to probe. | `REFERENCES/DeepInterview` (rubric scoring) | `app/services/job_fit_service.py:evaluate_job_fit`, `app/models/schemas.py:JobFitResult` | Vector overlap + weighted scoring logic | Normalized match matrix (technical/exp/proj) | Expand missing skill categorization | `pydantic` | Skewed scoring on thin resumes | P0 |
| 4 | **Step 3 — Level 1: Screening Interview** | Generates screening focus areas, basic resume probing, role fit questions. | `REFERENCES/interview-memory-agent` | `app/services/interview_planner.py:create_interview_plan`, `app/models/schemas.py:InterviewLevelPlan` | `InterviewLevelPlan` generator | Screening prompt templates | Ground questions strictly on candidate experience | `pydantic`, `google-genai` | Generic "tell me about yourself" default | P0 |
| 5 | **Step 3 — Level 2: Competency Interview** | Generates competency-focused scenarios, STAR questions, and technical depth queries. | `REFERENCES/DeepInterview` | `app/services/interview_planner.py:create_interview_plan`, `app/services/adaptive_engine.py` | Core question generator | Dynamic competency switching logic | Ensure questions reference specific resume claims | `pydantic` | Repetitive question themes | P0 |
| 6 | **Step 3 — Level 3: Deep-Dive Interview** | Simulates tough interviewer with dynamic follow-ups, counter-questions, edge cases. | `REFERENCES/ai-interview-simulator` (turn loop) | `app/services/adaptive_engine.py:evaluate_turn`, `app/models/schemas.py:TurnEvaluation` | `evaluate_turn` state machine | Resume claim verification probe loop | Ensure previous answer drives next question | `google-genai` | Endless looping on weak answers | P0 |
| 7 | **Voice AI Interview (Mandatory)** | Dual-mode: Gemini 2.0 Flash Multimodal Live WebSocket + Whisper/Web Speech API. | `REFERENCES/julius_ai` (WebSockets) | `app/routers/interview.py`, `app/services/gemini_live.py:GeminiLiveSession`, `static/js/app.js` | WebSocket session pipeline & Web Audio API recorder | PCM 16kHz audio chunking & fallback STT/TTS | Hook adaptive state machine directly into WS loop | `websockets`, `google-genai` | WS disconnects / audio latency | P0 |
| 8 | **Video Interview (Bonus / Preferred)** | Camera preview feed integrated into interview screen dashboard. | `REFERENCES/julius_ai` | `static/index.html`, `static/js/app.js:startWebcam` | Canvas element & MediaDevices API stream | Audio waveform / speaking pace indicator | Polish video canvas overlay styling | Web API `getUserMedia` | Browser permission denial | P1 |
| 9 | **Adaptive Interview Intelligence** | Multi-turn memory tracking JD, resume, past answers, weaknesses, difficulty adjustment. | `REFERENCES/interview-memory-agent` | `app/services/adaptive_engine.py`, `app/models/schemas.py:AdaptiveState` | `AdaptiveState` Pydantic model & turn history persistence | Automated level transition logic (Screening -> Deep Dive) | Persist `AdaptiveState` inside DB `Interview` row | `sqlalchemy` | Context window limit on long sessions | P0 |
| 10 | **Step 4 — Overall & Competency Scores** | 0-100 overall score + 7 core competencies (Role Fit, Tech Knowledge, Problem Solving, etc.). | `REFERENCES/DeepInterview` | `app/services/readiness_service.py:compute_competency_scorecard`, `app/models/schemas.py:CompetencyScore` | Competency scorecard calculation engine | Weighting adjustments based on role domain | Integrate turn evaluations into final weighted score | `pydantic` | Uncalibrated score distribution | P0 |
| 11 | **Question-Level Feedback** | Detailed turn-by-turn rubric evaluation (What was good, What could be better, Ideal direction). | `REFERENCES/ai-interview-simulator` | `app/services/adaptive_engine.py:evaluate_turn`, `app/services/report_service.py` | `TurnEvaluation` schema & DB storage | Structured turn-level report formatter | Render question cards in UI | `sqlalchemy`, `pydantic` | Missing answer context in report | P0 |
| 12 | **Strengths & Weaknesses Identification** | Extracted from aggregated turn evaluations and competency scores. | `REFERENCES/DeepInterview` | `app/services/report_service.py:generate_comprehensive_report` | Automated synthesis of positive/negative indicators | Evidence-backed bullet generator | Remove generic statements ("good communication") | `google-genai` | Duplicate strength/weakness items | P0 |
| 13 | **Preparation Gaps Breakdown** | Prioritized preparation plan (Priority 1, 2, 3) with JD requirements & study topics. | `REFERENCES/interview-memory-agent` | `app/services/readiness_service.py:generate_preparation_gaps`, `app/models/schemas.py:PrepGapItem` | Gap item generator and priority sorting | Hands-on practice task recommendation | Align gaps directly with missing JD skills | `pydantic` | Vague study topic recommendations | P0 |
| 14 | **Interview Readiness Assessment** | Clear status indicator (🔴 Not Ready, 🟠 Needs Prep, 🟡 Ready, 🟢 Strong Candidate). | `REFERENCES/DeepInterview` | `app/services/readiness_service.py:compute_readiness_assessment`, `app/models/schemas.py:ReadinessAssessment` | 4-tier readiness classifier with rationale & blockers | Automated blocker extraction from weak competencies | Render readiness badge on dashboard and report | `pydantic` | Score border mismatch | P0 |
| 15 | **User Journey & Navigation** | Step-by-step wizard: Upload -> Analysis -> Job Fit -> 3-Level Simulator -> Report. | `REFERENCES/julius_ai` | `static/index.html`, `static/js/app.js`, `static/js/report-view.js` | Single-Page App (SPA) view router | Progress steps indicator bar | Synchronize UI views with backend WS state | Vanilla JS, CSS3 | Navigation state loss on refresh | P0 |
| 16 | **Longitudinal History (Bonus)** | Progress tracking & performance comparison across repeat interviews. | `REFERENCES/interview-memory-agent` | `app/services/longitudinal_service.py`, `app/routers/report.py` | `LongitudinalComparison` service & history endpoint | Competency growth delta calculations | Display history timeline on dashboard | `sqlalchemy` | Incomplete session history data | P1 |

---

## Component Matrix Summary

### 1. Reusable Base Modules (`InterVU-AI`)
- `app/models/schemas.py`: Pydantic schemas for Role Analysis, Candidate Analysis, Job Fit, 3-Level Plan, Adaptive Engine, Readiness, and Comprehensive Report.
- `app/models/db_models.py`: Async SQLAlchemy models (`Interview`, `InterviewReportDB`, `TurnEvaluationDB`).
- `app/services/jd_service.py`, `app/services/resume_service.py`, `app/services/job_fit_service.py`, `app/services/interview_planner.py`.
- `app/services/adaptive_engine.py`, `app/services/readiness_service.py`, `app/services/longitudinal_service.py`, `app/services/report_service.py`.
- `app/services/prompt_builder.py`: Generates the System Prompt for the 3-level adaptive interviewer persona ("Wayne").
- `tests/test_adaptive_engine.py`: Unit & integration test suite.

### 2. Selective Adaptation from References
- **From `DeepInterview`**: Multi-dimensional scoring rubrics, 7-competency scorecard formulation, and 4-tier readiness classification.
- **From `ai-interview-simulator`**: Dynamic turn-level evaluation schema (rubric scoring across correctness, depth, reasoning, confidence) and dynamic follow-up decision logic (`DEEPEN`, `CHALLENGE`, `SIMPLIFY`).
- **From `interview-memory-agent`**: Candidate memory state tracking, claim verification probing, and longitudinal progress comparison across interview sessions.
- **From `julius_ai`**: Real-time WebSocket streaming pipeline handling audio/video state, live speech-to-text, text-to-speech fallback, and SPA step navigation UX.
