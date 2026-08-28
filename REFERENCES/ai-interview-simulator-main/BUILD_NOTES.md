# BUILD NOTES — AI Interview Simulator

A BYOK (bring-your-own-key) web app: configure a mock interview (role, seniority,
style, focus areas, difficulty) plus your own provider/API key, and an AI runs an
**adaptive** mock interview — it asks, reads each answer, decides whether to follow
up or advance, and adjusts difficulty — then produces a structured feedback report
with per-competency scores, a competency **radar**, strengths/improvements, model
answers, and an exportable report.

- Pure Python standard-library backend (no pip).
- Zero-build, zero-dependency vanilla ES-module frontend (hand-rolled SVG radar).
- Keys flow **browser → localhost server → provider** only. Never stored, never logged.
- Runs fully **offline** via a built-in mock provider (no key, no network).

Architecture mirrors the real-verified BYOK layer of product-031 (server proxy +
`providers.js` + error mapping), with an interview-specific mock provider and five
cooperating subsystems over one shared session model.

---

## Run it

Requires Python 3.8+ (no packages).

```bash
# from repo/
python server.py --port 8011
# then open http://127.0.0.1:8011
```

Pick **Demo — offline mock (no key)** as the provider to try the whole adaptive
interview with no key and no network. Or pick any real provider (OpenAI, Anthropic,
Gemini, DeepSeek, Zhipu GLM, Moonshot, or a Custom/relay base URL), paste your key,
press **Test key**, fill in a role, and **Start interview**.

Force the mock for every request (e.g. CI/demo):

```bash
SIM_MOCK=1 python server.py --port 8011
```

## Test it

```bash
python tests/run.py
```

Stdlib `unittest`, no key and no network: the server's upstream call is
monkeypatched and the mock provider is exercised directly.

---

## Module map

### Backend
| File | Role |
| --- | --- |
| `server.py` | Pure-stdlib server. Serves `web/` and `samples/`; proxies `POST /api/chat` and `/api/validate` to the chosen OpenAI-compatible provider (Bearer auth). Maps upstream HTTP errors to stable types. Contains the **offline mock provider** that synthesizes schema-valid `plan` / `question` / `evaluate` / `report` JSON so the whole interview runs with no key. Env: `SIM_PORT`, `SIM_HOST`, `SIM_MOCK`, `SIM_TIMEOUT`. |

### Frontend — `web/src/` (the five subsystems + shared model)
| File | Subsystem | Role |
| --- | --- | --- |
| `designer.js` | 1. Interview Designer | Turns the `Config` into a `Plan`: competencies to probe, a 1–5 rubric, and seed questions. Constrained JSON with repair/retry; always degrades to a deterministic fallback plan. |
| `interviewer.js` | 2. Adaptive Interviewer | The agentic loop. `decideNextMove()` is a pure, testable policy: follow up on weak answers, advance to the least-covered competency, adapt difficulty, wrap up on coverage/budget. `generateQuestion()` phrases the chosen question (one model call). |
| `evaluator.js` | 3. Answer Evaluator | Scores each answer per competency against the rubric with rationale (constrained JSON), and maintains the **running competency estimates** (`aggregateCompetencies`) that feed the live meter and the radar. |
| `providers.js` | 4. BYOK Provider Runtime | **Reused from product-031.** Registry of OpenAI/Anthropic/Gemini/DeepSeek/Zhipu/Moonshot + Custom relay + offline mock. `createClient().chat/validateKey`, typed `ProviderError`, `ERROR_COPY`, `UsageMeter`. |
| `report.js` | 5. Feedback & Report | Aggregates scores → narrative (summary/verdict/strengths/improvements) + a model answer per competency; **Markdown/JSON export**. Synthesizes a complete report if the model call fails. |
| `radar.js` | — | Hand-rolled, **zero-dependency SVG competency radar** (grid rings, spokes, ticks, gradient data polygon, labels). Returns an SVG string. |
| `session.js` | — | The shared data model (`Config`, `Session`, `Turn`, `Plan`, `Rubric`) + derivations (coverage, counts) + **localStorage persistence** (`HistoryStore`, `ProgressStore`) for history and refresh-safe resume. |
| `util.js` | — | Pure helpers: tolerant **JSON extraction/repair** (reused from 031), score coercion, small formatting. |
| `app.js` | — | UI orchestration: provider panel + key safety, interview config, the chat loop, the live competency meter, every UI state (hero / designing / thinking / errors / report), export, history drawer, cancel/restart, autosave + resume. |

### Shared data model
```
Config  { role, level, style, focus[], difficulty, maxQuestions, providerId }
Rubric  { scale, levels[{score,label,descriptor}], note }
Plan    { competencies[{id,name,description,weight}], rubric, seedQuestions[] }
Turn    { id, who:'interviewer'|'candidate', text, mode?, competencyId?, difficulty?,
          eval?:{ scores[{competencyId,competency,score,rationale}], overall, signal, highlight, gap } }
Session { id, createdAt, updatedAt, config, plan, turns[], difficulty, status, report? }
```

### The four model calls (each tagged with an `Action:` marker the mock parses)
`plan` → competencies + rubric + seed questions · `question` → next adaptive question ·
`evaluate` → per-competency scores + signal · `report` → narrative + model answers.

### Samples & tests
| Path | Role |
| --- | --- |
| `samples/preset-*.json` | Three ready-to-load interview configs (SWE — New Grad, PM — Mid, Data Analyst — Intern). |
| `samples/completed-session-swe.json` | A full scored session for the offline **View a sample report** demo. |
| `samples/edge-cases.md` | The `Config` schema + documented edge cases and how each is handled. |
| `tests/interview_logic.py` | Python port of the interviewer policy + evaluator aggregation + JSON repair (kept in lock-step with the JS). |
| `tests/test_evaluator.py` | Scoring, running aggregation, weighted overall, JSON repair, and a consistency check on the shipped sample session. |
| `tests/test_interviewer.py` | Adaptive policy: opening, follow-up-on-weak, advance-on-strong, difficulty clamps, least-covered selection, termination, full-loop. |
| `tests/test_server_endpoints.py` | Server endpoints with **mocked `urllib`**: mock plan/question/evaluate/report, real proxy auth, and the full error-type mapping. |
| `tests/run.py` | Discovers and runs the suite. |

---

## States & resilience
Empty/hero · designing (plan) · thinking (question/eval) · interviewing chat with a
live competency meter · report dashboard (radar + breakdown + model answers + export).
Every provider error (invalid key / rate limit / balance / timeout / model missing /
network) is mapped to friendly, retryable copy. The in-progress session autosaves to
localStorage every turn (refresh-safe resume), and a Stop/Restart control cancels
in-flight requests cleanly.

## Security
The API key is sent only to the local server and on to the chosen provider. It is
never written to disk server-side and never logged. "Remember on this device" stores
the key in `localStorage` only (the user's own browser), opt-in.
