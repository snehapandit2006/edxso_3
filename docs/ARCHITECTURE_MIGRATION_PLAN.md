# Architecture Migration Plan

## 1. Executive Summary

This document details the final production architecture for **InterVU-AI — AI Interview Accelerator**. The target system adapts the base application into a 3-level adaptive interview engine powered by Google Gemini (Multimodal Live API + Structured JSON schemas), async FastAPI, SQLite/SQLAlchemy, and modern Vanilla JS/CSS frontends.

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    subgraph Client ["Frontend (Single-Page Web Application)"]
        UI["Dashboard & Input Wizard\n(JD + Resume Upload)"]
        RoleView["Role Analysis & Job Fit View"]
        InterviewRoom["3-Level Adaptive Interview Room\n(Voice/Video Streaming + Live Transcript)"]
        ReportDashboard["Comprehensive Performance Report\n(Scorecard, Gaps, Readiness, Longitudinal)"]
    end

    subgraph Backend ["FastAPI Application Server"]
        RouterAnalyze["POST /api/analyze\n(JD & Resume Parser)"]
        RouterReport["POST /api/report\n(Comprehensive Report Generator)"]
        RouterHistory["GET /api/history/longitudinal\n(Longitudinal Tracker)"]
        RouterWS["WS /ws/interview/{session_id}\n(Live WebSocket Orchestrator)"]

        subgraph Services ["Core Engine Services"]
            JDService["JD Parsing Service"]
            ResumeService["Resume Parsing Service"]
            FitEngine["Job Fit Engine"]
            Planner["3-Level Interview Planner"]
            AdaptiveEngine["Adaptive State Machine & Turn Evaluator"]
            ReadinessService["Readiness & Gap Analysis Service"]
            LongitudinalService["Longitudinal Comparison Service"]
            PromptBuilder["System Prompt Builder ('Wayne')"]
        end

        subgraph LLM ["LLM & Voice Layer"]
            GeminiLive["Gemini Live WebSockets / Multimodal API"]
            GeminiJSON["Gemini Structured JSON Output Engine"]
        end

        subgraph DB ["Data & Storage Layer"]
            SQLite["SQLite Database (Async SQLAlchemy)"]
            LocalFileStorage["Local / GCS Storage Fallback"]
        end
    end

    UI --> RouterAnalyze
    RouterAnalyze --> JDService
    RouterAnalyze --> ResumeService
    RouterAnalyze --> FitEngine
    RouterAnalyze --> Planner
    RoleView --> UI
    InterviewRoom --> RouterWS
    RouterWS --> AdaptiveEngine
    RouterWS --> GeminiLive
    AdaptiveEngine --> GeminiJSON
    InterviewRoom --> RouterReport
    RouterReport --> ReadinessService
    RouterReport --> SQLite
    RouterReport --> LocalFileStorage
    ReportDashboard --> RouterHistory
    RouterHistory --> LongitudinalService
    LongitudinalService --> SQLite
```

---

## 3. Data Flow & Lifecycle Phases

### Phase 1: Intake & Role/Candidate Intelligence
1. Candidate pastes or uploads Job Description (JD) and Resume (PDF/text).
2. `POST /api/analyze` triggers `parse_job_description` and `parse_resume`.
3. `JobFitService` evaluates candidate alignment against JD, outputting fit percentage, strengths, missing skills, and resume claims.
4. `InterviewPlanner` generates a 3-level interview plan (`Level 1: Screening`, `Level 2: Competency`, `Level 3: Deep Dive`).

### Phase 2: Live Adaptive Interview Loop
1. Candidate enters the 3-Level Interview Room.
2. WebSocket connection initialized (`WS /ws/interview/{session_id}`).
3. Prompt builder constructs dynamic system instructions grounding persona "Wayne" on JD, Candidate Analysis, Job Fit, and 3-Level plan.
4. On candidate response (voice audio / text transcript), `AdaptiveEngine.evaluate_turn`:
   - Scores turn performance across 7 rubric dimensions.
   - Evaluates dynamic decision action (`FOLLOW_UP`, `DEEPEN`, `CHALLENGE`, `SIMPLIFY`, `ADVANCE_LEVEL`).
   - Transitions state across levels and difficulty tiers.
   - Stores `TurnEvaluationDB` in SQLite.

### Phase 3: Comprehensive Report & Readiness Assessment
1. Session completion triggers `POST /api/report`.
2. `ReadinessService` calculates:
   - Competency scorecard (Role Fit, Technical Knowledge, Problem Solving, Communication, Confidence, Depth, Behavioral Fit).
   - 4-tier readiness badge (🔴 `NOT_READY`, 🟠 `NEEDS_PREPARATION`, 🟡 `INTERVIEW_READY`, 🟢 `STRONG_CANDIDATE`).
   - Actionable preparation gaps (Priority 1, 2, 3 with JD requirement, evidence, and study tasks).
3. Report persisted locally / in GCS and saved in SQLite database.

### Phase 4: Longitudinal History & Improvement Tracking
1. Candidate accesses `GET /api/history/longitudinal`.
2. `LongitudinalService` evaluates session deltas, score trends over time, and competency growth.

---

## 4. Key Architectural Guarantees

1. **Zero Fabrication & Schema Enforcement**: All LLM interactions use strict Pydantic schema validation. Fallbacks are powered by deterministic rule engines to guarantee system stability even under API outages.
2. **Low Latency Voice Pipeline**: Dual-mode strategy leveraging Gemini Live WebSockets for real-time multimodal audio streaming with Web Speech / Speech-to-Text fallback.
3. **Turn-Level Auditability**: Every turn evaluation is persisted with granular scores, rationale, decision action, and ideal direction.
