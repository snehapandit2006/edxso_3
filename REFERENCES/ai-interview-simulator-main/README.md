<a id="top"></a>

<div align="center">

# 🎤 AI Interview Simulator

### Practice a real, *adaptive* mock interview — run by the AI model *you* choose, on the key *you* own — and walk away with scored, structured feedback.

**Configure the interview (role · seniority · style · focus areas · difficulty) → an AI conducts a live, adaptive interview that follows up on weak answers and adjusts difficulty → get per-competency scores, a competency radar, strengths, improvements, model answers, and an exportable report.**

<br/>

[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)
&nbsp;![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)
&nbsp;![JavaScript ES Modules](https://img.shields.io/badge/JavaScript-ES_Modules-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
&nbsp;![BYOK](https://img.shields.io/badge/BYOK-bring_your_own_key-7c3aed?style=flat-square)
&nbsp;![Providers: 6 + Custom](https://img.shields.io/badge/Providers-6_presets_%2B_Custom-0ea5e9?style=flat-square)
&nbsp;![Dependencies: zero](https://img.shields.io/badge/dependencies-zero-16a34a?style=flat-square)
&nbsp;![Tests: 42 passing](https://img.shields.io/badge/tests-42_passing-2ea44f?style=flat-square)

<br/>

**[ 🎬 Demo ](#-demo-and-screenshots)** · **[ ⚡ Quick Start ](#-quick-start)** · **[ 🧠 How It Works ](#-how-it-works)** · **[ 🔑 Bring Your Own Key ](#-bring-your-own-key)**

<br/>

<img src="docs/assets/demo.gif" alt="The AI Interview Simulator running a live adaptive mock interview — configuring a role, answering questions, watching the competency meter update, and ending on a scored report with a radar chart" width="92%" />

<sub>↑ A real run — configure a role, the AI asks role-specific questions and follows up on a weak answer, the live competency meter updates, and the session ends on a scored report with a competency radar.</sub>

</div>

---

## 📑 Table of Contents

- [🧩 The Problem](#-the-problem)
- [🤔 Why Existing Approaches Fall Short](#-why-existing-approaches-fall-short)
- [✨ What It Does](#-what-it-does)
- [🚀 Key Features](#-key-features)
- [⚖️ How It Compares](#-how-it-compares)
- [🎬 Demo and Screenshots](#-demo-and-screenshots)
- [⚡ Quick Start](#-quick-start)
- [🔍 Example Input and Output](#-example-input-and-output)
- [🎯 Use Cases](#-use-cases)
- [🧠 How It Works](#-how-it-works)
- [🔑 Bring Your Own Key](#-bring-your-own-key)
- [📁 Project Structure](#-project-structure)
- [🗺️ Roadmap](#-roadmap)
- [⚠️ Limitations](#-limitations)
- [📄 License](#-license)

---

## 🧩 The Problem

Interview prep is the part of a job search with the worst feedback loop. You can *read* a thousand "top 50 questions" lists, but reading is not rehearsing. The moment that actually matters — being asked a pointed question, giving a shaky answer, and getting **pressed on exactly the weak spot** — is the one you can't practice alone. Real interviewers **adapt**: they follow up where you wobble, push harder when you're cruising, and weigh your answers across the **competencies** the role actually needs. A static question list does none of that, and a mock partner who can do all of it is expensive and hard to schedule.

What you really want is a tireless interviewer that knows the **role**, runs a **real adaptive conversation**, and then hands you an honest, **scored** scorecard of where you're strong and where you'll get cut.

## 🤔 Why Existing Approaches Fall Short

- **📋 Static question lists** are fixed and passive. They never react to *your* answer, never follow up, and never tell you whether what you said was actually any good.
- **💬 Generic AI chat** *can* role-play an interviewer, but only as well as you keep prompting it — it has no structured plan, drifts off the role, rarely scores you against a rubric, and gives you no radar, no verdict, no report.
- **🔒 Closed interview-prep products** lock you to one vendor's model, route your answers through their servers, and gate the useful feedback (scores, model answers, export) behind a subscription.

The gap: nobody gives you a **role-aware, genuinely adaptive interviewer** that **scores you per competency** and produces a **structured, exportable report** — while running on **your** model, on **your** key, with your answers kept **local**.

## ✨ What It Does

**AI Interview Simulator** is a **bring-your-own-key (BYOK) web app** that turns a short interview config into a complete, adaptive mock-interview experience:

- 🎯 **Configure it.** Set the **role**, **seniority**, **interview style**, **focus areas**, **difficulty**, and how many questions you want. A structured config — not a freeform prompt you have to re-explain every time.
- 🧠 **Live it.** An AI **designs a plan** (the competencies to probe + a 1–5 rubric), then **conducts the interview**: it asks role-specific questions, **reads each answer**, and decides whether to **follow up on a weak spot**, **advance** to a less-covered competency, or **adjust the difficulty** — with a live competency meter updating as you go.
- 📊 **Learn from it.** At the end you get a **structured report**: a verdict, **per-competency scores**, a hand-drawn **competency radar**, your **strengths** and **improvements**, and a **model answer** for each competency.
- 📦 **Keep it.** Export the report to **Markdown** or **JSON**. Sessions autosave locally, reopen from history, and **resume** after a refresh.
- 🔑 **Own it.** Bring **your** model and **your** key across **6 providers + a Custom relay**. The key is proxied through your own machine and is **never stored or logged**.

---

## 🚀 Key Features

| | Feature | What it does |
| :--: | --- | --- |
| 🎯 | **Structured interview config** | Role, seniority, style, focus areas, difficulty, and a question budget — a real `Config`, not a one-off prompt. |
| 📋 | **AI-designed plan** | The Interview Designer turns your config into the **competencies** to probe, a **1–5 rubric**, and seed questions. |
| 🔁 | **Genuinely adaptive** | A pure, testable policy **follows up on weak answers**, advances to the **least-covered** competency, and **adapts difficulty**. |
| 📝 | **Per-competency scoring** | Every answer is scored against the rubric **with a rationale**; running estimates feed a **live competency meter**. |
| 📡 | **Competency radar** | A hand-rolled, **zero-dependency SVG radar chart** visualizes strengths and gaps at a glance. |
| 🧾 | **Structured report** | Verdict, strengths, improvements, and a **model answer per competency** — exportable to **Markdown / JSON**. |
| 🔑 | **BYOK · 6 providers + Custom** | OpenAI · Anthropic · Gemini · DeepSeek · Zhipu GLM · Moonshot Kimi · Custom relay. |
| 🔒 | **Key never stored or logged** | Proxied **browser → localhost → provider** only; server logs are method + path only. |
| 💾 | **History + Resume** | Local autosave **every turn**, reopen past sessions, and a refresh-safe **Resume**. |
| 🧪 | **No-key demo + tests** | A built-in **offline mock provider** and **42 passing** standard-library tests. |
| ⚙️ | **Zero dependencies** | Python standard-library server, vanilla ES-module frontend — **no pip, no build step**. |

## ⚖️ How It Compares

| Capability | 🎤 **AI Interview Simulator** | 💬 Generic AI chat | 📋 Static question lists |
| --- | :--: | :--: | :--: |
| Runs a real **adaptive** interview (asks → reads → reacts) | ✅ policy-driven | ⚠️ only while you keep prompting | ❌ fixed list |
| **Role / seniority / style / focus / difficulty** aware | ✅ structured config | ⚠️ re-explained each time | ⚠️ pick a list |
| **Follows up on weak answers**, adapts difficulty | ✅ | ❌ | ❌ |
| **Per-competency scores** + rationale | ✅ rubric-based | ❌ | ❌ |
| **Competency radar** + strengths / improvements | ✅ | ❌ | ❌ |
| **Model answer** per competency | ✅ | ⚠️ only if you ask | ⚠️ sometimes |
| **Exportable report** | ✅ Markdown · JSON | ⚠️ copy-paste | ❌ |
| Use **any model / your own key** | ✅ 6 providers + Custom | ⚠️ locked to one vendor | n/a |
| **Key privacy** | ✅ local proxy, never stored/logged | ⚠️ vendor servers | n/a |
| **Runs locally**, no build / no pip | ✅ stdlib + vanilla ES modules | n/a | ⚠️ site / app |

## 🎬 Demo and Screenshots

A full run — configure the interview, answer adaptive questions while the competency meter tracks you live, then land on a scored report:

<div align="center">

<img src="docs/assets/screenshot-1.png" alt="The configuration screen — pick a provider and paste a key (or choose the offline demo), then set role, seniority, style, focus areas, and difficulty" width="90%" />

<sub><b>1 · Configure.</b> Choose a provider, paste your key (or pick the offline demo), then set the role, seniority, style, focus areas, and difficulty.</sub>

<br/><br/>

<img src="docs/assets/screenshot-2.png" alt="The live interview — the AI asks a role-specific question while a competency meter and per-answer evaluation chips update in real time" width="90%" />

<sub><b>2 · Interview.</b> The AI asks role-specific questions and follows up on weak answers; the **competency meter** and per-answer **evaluation chips** update in real time.</sub>

<br/><br/>

<img src="docs/assets/screenshot-3.png" alt="The report dashboard — a competency radar chart with per-competency scores, strengths, improvements, and model answers" width="90%" />

<sub><b>3 · Report.</b> The session ends on a dashboard: a **competency radar**, per-competency scores, strengths, improvements, model answers — ready to export.</sub>

</div>

## ⚡ Quick Start

> **Requirements:** Python **3.8+**. That's it — no `pip install`, no Node, no build step.

```bash
# 1) Get the code
git clone https://github.com/your-org/ai-interview-simulator.git
cd ai-interview-simulator

# 2) Run the server (Python standard library only)
python server.py --port 8011

# 3) Open the app in your browser
#    →  http://127.0.0.1:8011/
```

Then, in the browser:

1. **Pick a provider** — OpenAI · Anthropic · Gemini · DeepSeek · Zhipu GLM · Moonshot Kimi · or **Custom**.
2. **Paste your API key** (optionally click **Test key** to validate it with a tiny 1-token call).
3. **Configure the interview** — role, seniority, style, focus areas, difficulty, and question budget.
4. **Start interview** — answer each question; watch the live **competency meter** adapt as the AI follows up.
5. **Get your report** — radar, per-competency scores, strengths / improvements, and model answers — then **export** to Markdown / JSON.

### 🧪 No API key? Run the offline demo

Everything works with **no key and no network** via the built-in mock provider:

```bash
# Force the offline mock provider for the whole server:
SIM_MOCK=1 python server.py --port 8011
```

…or simply pick the **"Demo — offline mock (no key)"** provider, load a **sample preset** (SWE — New Grad · PM — Mid · Data Analyst — Intern), or click **View a sample report** to see a finished scorecard.

### ✅ Run the tests

```bash
python tests/run.py    # 42 standard-library unit tests — no pip, no network, no key
```

---

## 🔍 Example Input and Output

**Input** — a structured interview config (set in the UI; shown here as the underlying `Config`):

```json
{
  "role": "Backend Engineer",
  "level": "Mid",
  "style": "Pragmatic",
  "focus": ["System design", "Databases", "APIs"],
  "difficulty": "medium",
  "maxQuestions": 8,
  "providerId": "deepseek"
}
```

**During the interview** — each answer is scored against the rubric, and the **signal** drives the next move (here: *follow up on a weak spot*):

```json
{
  "overall": 3,
  "signal": "follow_up",
  "highlight": "Good instinct to shard by tenant.",
  "gap": "Didn't address cache invalidation or consistency trade-offs.",
  "scores": [
    { "competencyId": "sys_design", "competency": "System Design", "score": 3,
      "rationale": "Identified the bottleneck but skipped how stale reads are handled." }
  ]
}
```

**Output** — a structured report (trimmed for readability):

```json
{
  "verdict": "Strong hire",
  "summary": "Reasons clearly about trade-offs and recovers well under follow-up...",
  "competencies": [
    { "name": "System Design", "score": 4.0, "weight": 0.4 },
    { "name": "Databases",     "score": 3.5, "weight": 0.35 },
    { "name": "APIs",          "score": 4.0, "weight": 0.25 }
  ],
  "strengths":    ["Clear trade-off reasoning", "Strong API modeling"],
  "improvements": ["Tighten consistency/caching answers", "Name failure modes earlier"],
  "modelAnswers": [
    { "competency": "System Design",
      "answer": "Start from the read/write ratio, shard by tenant, and put an explicit cache-invalidation strategy..." }
  ]
}
```

The same report exported as **Markdown** is a clean, shareable scorecard:

```markdown
# Interview Report — Backend Engineer (Mid)

**Verdict:** Strong hire   ·   **Overall:** 3.8 / 5

## Competency scores
- **System Design** — 4.0 / 5
- **Databases** — 3.5 / 5
- **APIs** — 4.0 / 5

## Strengths
- Clear trade-off reasoning
- Strong API modeling

## Improvements
- Tighten consistency / caching answers
- Name failure modes earlier
```

You can also export the full session as **JSON** to re-open it later, or keep it in local history.

## 🎯 Use Cases

- 🎓 **Students & new grads** rehearsing for campus and early-career interviews — with a scorecard that shows exactly what to fix before the real thing.
- 🧭 **Active job-seekers** drilling a specific role and seniority, practicing follow-ups under pressure, and tracking improvement across sessions.
- 🔁 **Career switchers** stress-testing a new role's competencies and getting model answers to learn the shape of a strong response.
- 🧑‍🏫 **Career centers & bootcamps** offering students a private, on-their-own-key way to run unlimited realistic mock interviews.
- 🧑‍💼 **Hiring teams & mentors** sanity-checking a rubric or generating consistent practice questions and model answers for a role.
- 🔐 **Privacy-minded practitioners** who want a model-agnostic, local alternative to hosted prep tools — on their own key.

---

## 🧠 How It Works

Five cooperating subsystems share **one session data model** and move through a single loop:
**config → plan → adaptive Q&A → evaluate → report**. The heart of the product is the loop in the middle — the interviewer *reads* each evaluation and decides the next move.

```mermaid
flowchart TD
    U(["🧑 You — role · seniority · style · focus · difficulty + your own API key"]) --> CFG

    subgraph S1["1 · Interview Designer — designer.js"]
      CFG["Config → Plan:<br/>competencies · 1–5 rubric · seed questions"] --> PLAN[("📋 Interview plan")]
    end

    PLAN --> LOOP

    subgraph LOOP["🔁 Adaptive interview loop"]
      direction TB
      MOVE{"decideNextMove()<br/>follow up · advance · adapt difficulty · wrap up"}

      subgraph S2["2 · Adaptive Interviewer — interviewer.js"]
        MOVE --> Q["generateQuestion():<br/>phrase the next question"]
      end

      Q --> ANS(["🗣️ Your answer"])

      subgraph S3["3 · Answer Evaluator — evaluator.js"]
        ANS --> EV["score per competency vs rubric<br/>+ running estimates"]
      end

      EV -->|"updates the live meter"| MOVE
    end

    MOVE -->|"coverage / budget reached"| REP

    subgraph S5["5 · Feedback &amp; Report — report.js + radar.js"]
      REP["aggregate → verdict · strengths · improvements<br/>model answers · SVG radar"] --> OUT(["📄 Exportable report — Markdown / JSON"])
    end

    subgraph S4["4 · BYOK Provider Runtime — providers.js + server.py"]
      PR["Local proxy /api/chat · /api/validate:<br/>OpenAI-compatible · typed errors"]
    end

    PLAN <-.->|"model call"| PR
    Q <-.->|"model call"| PR
    EV <-.->|"model call"| PR
    REP <-.->|"model call"| PR
    PR <-->|"key forwarded once, never stored"| LLM[("🤖 Your chosen model:<br/>OpenAI · Anthropic · Gemini ·<br/>DeepSeek · GLM · Kimi · Custom")]
```

**The loop in words:**

1. **Interview Designer** turns your `Config` into a `Plan` — the competencies to probe, a 1–5 rubric, and seed questions — via constrained JSON with repair/retry, and **always degrades to a deterministic fallback plan** if a model misbehaves.
2. **Adaptive Interviewer** runs the agentic loop. `decideNextMove()` is a **pure, testable policy**: follow up on weak answers, advance to the **least-covered** competency, **adapt difficulty** within clamps, and wrap up on coverage or budget. `generateQuestion()` phrases the chosen question in one model call.
3. **Answer Evaluator** scores each answer **per competency against the rubric with a rationale**, and maintains the **running competency estimates** that feed the live meter and the radar.
4. **BYOK Provider Runtime** sends every call to the **local** `/api/chat` (or `/api/validate`), which proxies to your chosen provider and normalizes errors into typed kinds the UI renders (`invalid_key`, `rate_limit`, `balance`, `model_unavailable`, `timeout`, `network`, …).
5. **Feedback & Report** aggregates the scores into a verdict, strengths, improvements, and a model answer per competency, draws the **zero-dependency SVG radar**, and exports Markdown / JSON.

> 🛠️ **Backend:** a single `server.py` using only the Python standard library (`http.server`, `urllib.request`, `json`) — it serves `web/` with correct ES-module MIME types, proxies provider calls, and contains the **offline mock provider** that synthesizes schema-valid `plan` / `question` / `evaluate` / `report` JSON. **Frontend:** static `index.html` + vanilla ES modules, with the radar chart **hand-rolled in SVG** (no chart library, no CDN, no build).

---

## 🔑 Bring Your Own Key

Every preset speaks the **OpenAI `/chat/completions`** shape, so the app is provider-neutral and bundles **no provider SDKs**. Pick a preset (the model field is always editable) or use **Custom** to point at any OpenAI-compatible base URL — relays, self-hosted gateways (中转站), LiteLLM, NVIDIA NIM, and the like.

| Provider | Default model | Where to get a key |
| --- | --- | --- |
| **OpenAI** | `gpt-4o-mini` | platform.openai.com/api-keys |
| **Anthropic (Claude)** | `claude-haiku-4-5` *(via OpenAI-compatible endpoint)* | console.anthropic.com/settings/keys |
| **Google Gemini** | `gemini-2.0-flash` | aistudio.google.com/app/apikey |
| **DeepSeek** | `deepseek-chat` | platform.deepseek.com/api_keys |
| **Zhipu GLM** | `glm-4-flash` | open.bigmodel.cn/usercenter/apikeys |
| **Moonshot (Kimi)** | `moonshot-v1-8k` | platform.moonshot.cn/console/api-keys |
| **Custom / Relay (中转站)** | any OpenAI-compatible base URL + model | your relay / self-hosted / LiteLLM / NIM |
| **Demo — offline mock** | `mock-model` *(no key, no network)* | built in |

> ✔️ Verified end to end against **real DeepSeek** and **NVIDIA NIM** (NIM through the **Custom** relay option) — a genuinely adaptive interview, content-aware per-competency scoring, live difficulty adaptation, and a complete *"Strong hire"* report — in addition to the offline mock.

<details>
<summary><b>🔒 Privacy &amp; security — where your key actually goes</b></summary>

<br/>

- Your key is entered **in the browser at runtime**. It travels **browser → your local server (`localhost`) → the provider you picked**, and nowhere else.
- The local server forwards it **once** per request and **never writes it to disk and never logs it** — logging is method + path only.
- The key is held **in memory by default**. An explicit, opt-in **"Remember on this device"** checkbox stores it in your browser's `localStorage` only; **Clear** wipes it.
- A **Test key** action does a single 1-token call via `/api/validate` so you can confirm a key before starting.
- Your **answers** and the resulting **session/report** stay local too — autosaved to your browser's `localStorage`, never to a server.
- No key is needed at all for the offline mock — great for demos, screenshots, and CI.

</details>

---

## 📁 Project Structure

```text
repo/
├── server.py                     # Python-stdlib server: static files + /api/chat & /api/validate proxy + offline mock
├── web/
│   ├── index.html                # UI shell — provider panel, interview config, chat, competency meter, report
│   ├── styles.css                # dark "AI-wow" theme
│   ├── vendor/                    # kept local — no CDN, no build
│   └── src/
│       ├── session.js            # shared model: Config · Plan · Rubric · Turn · Session + history & resume stores
│       ├── designer.js           # ① Interview Designer — Config → competencies + rubric + seed questions
│       ├── interviewer.js        # ② Adaptive Interviewer — decideNextMove() policy + generateQuestion()
│       ├── evaluator.js          # ③ Answer Evaluator — per-competency scoring + running estimates
│       ├── providers.js          # ④ BYOK registry (6 presets + Custom + mock) + typed error mapping
│       ├── report.js             # ⑤ Feedback & Report — verdict / strengths / improvements + model answers + export
│       ├── radar.js              # hand-rolled, zero-dependency SVG competency radar chart
│       ├── util.js               # tolerant JSON extract/repair, score coercion, small formatting helpers
│       └── app.js                # UI orchestration: states, key safety, the chat loop, live meter, autosave
├── samples/                      # 3 preset configs + a full scored session + documented edge cases
├── tests/                        # stdlib unittest suite (no pip, no network, no key) — run via tests/run.py
├── docs/assets/                  # demo.gif + screenshot-1/2/3.png
├── .env.example  .gitignore  BUILD_NOTES.md  LICENSE  README.md
```

---

## 🗺️ Roadmap

> 🔭 These are **not yet implemented** — today's app is fully usable without them.

- [ ] **Voice / audio answers** (today the interview is text-only).
- [ ] **Resume / job-description ingestion** to auto-tailor the competencies and questions.
- [ ] More **export targets** (PDF, printable HTML) and a richer report layout.
- [ ] **Streaming** question and feedback tokens shown live during generation.
- [ ] **Session-over-session tracking** — trend your radar across multiple practice runs.
- [ ] More built-in **roles, personas, and sample reports**.

---

## ⚠️ Limitations

A few honest constraints, grouped here rather than scattered through the page:

- **The offline mock is deterministic.** The built-in mock synthesizes schema-valid `plan` / `question` / `evaluate` / `report` JSON so the *whole flow* runs with no key — but its scores are **illustrative, not a real assessment**. Bring a key for genuine, content-aware evaluation.
- **Text-only for now.** Answers are typed; there is no voice/audio input or speech analysis (it's on the roadmap).
- **Local, client-side app.** You run it yourself. There is **no hosted or public version**, and your history/reports live in your browser's local storage.
- **Interview quality depends on the model you bring.** Smaller or cheaper models give shallower follow-ups and coarser scoring than frontier models.
- **Preset model ids** are current as of the build and may drift as providers rename models — every model field is editable, or use **Custom**.
- A real provider needs **network access** to that provider (the offline mock needs none).

---

## 📄 License

Released under the **MIT License** — see [`LICENSE`](LICENSE). Use, modify, and distribute freely. You bring your own API key and pay only your chosen provider's usage.

---

<div align="center">

**Rehearse the hard questions. Score yourself honestly. Own your key.**

🎤 Built with the Python standard library + vanilla JavaScript — no build, no pip, no lock-in.

**[⬆ Back to top](#top)**

</div>
