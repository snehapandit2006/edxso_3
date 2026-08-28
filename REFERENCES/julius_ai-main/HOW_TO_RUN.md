# How to Run Julius AI

Julius AI is an AI-powered technical interview platform with real-time voice interaction, multi-stage interview agents, and a separate coding evaluation module.

---

## Prerequisites

- **Node.js** v18+ and **npm**
- **Docker** and **Docker Compose** (for MongoDB and Redis)
- API keys for the external services listed below

---

## 1. Clone & Install Dependencies

```bash
git clone <repo-url>
cd julius_ai
npm install
```

---

## 2. Configure Environment Variables

Create a `.env` file in the project root:

```env
# ─── AI / LLM ────────────────────────────────────────────────
GROQ_API_KEY=your_groq_api_key

# ─── Speech-to-Text ──────────────────────────────────────────
DEEPGRAM_API_KEY=your_deepgram_api_key

# ─── Text-to-Speech ──────────────────────────────────────────
ELEVEN_LABS_API_KEY=your_elevenlabs_api_key
# ELEVENLABS_VOICE_ID=optional_voice_id

# ─── Database ────────────────────────────────────────────────
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=julius
REDIS_URL=redis://localhost:6379

# ─── Application ─────────────────────────────────────────────
NEXT_PUBLIC_BASE_URL=http://localhost:3000
WS_PORT=8080

# ─── Code Execution (choose one) ─────────────────────────────
ONECOMPILER_ACCESS_TOKEN=your_onecompiler_token
# JUDGE0_RAPIDAPI_KEY=your_judge0_key
```

---

## 3. Start Databases

Start MongoDB and Redis using Docker Compose:

```bash
docker-compose up -d
```

This spins up:
- **MongoDB** on `localhost:27017`
- **Redis** on `localhost:6379`

---

## 4. Run the Application

### Development (recommended)

Starts the Next.js frontend and the WebSocket server concurrently:

```bash
npm run dev:all
```

Or start them separately in two terminals:

```bash
# Terminal 1 – WebSocket server (port 8080)
npm run ws-server

# Terminal 2 – Next.js frontend (port 3000)
npm run dev
```

### Production

```bash
npm run build
npm run start:all
```

---

## 5. Access the App

| Service | URL |
|---|---|
| Landing page | http://localhost:3000 |
| Interview interface | http://localhost:3000/interview |
| Coding test | http://localhost:3000/coding-test |
| Recruiter dashboard | http://localhost:3000/recruiter |

---

## 6. Verify Everything is Running

```bash
npm run health-check
```

Or test the WebSocket connection specifically:

```bash
npm run test-websocket
```

---

## Architecture Overview

```
Browser (Next.js :3000)
    │
    ├── REST API routes  →  MongoDB (data)
    │                   →  Redis (cache/sessions)
    │
    └── WebSocket (:8080)
            │
            ├── Deepgram  (speech-to-text)
            ├── ElevenLabs (text-to-speech)
            ├── Groq API   (interview agents)
            └── OneCompiler / Judge0 (code execution)
```

---

## Available Scripts

| Command | Description |
|---|---|
| `npm run dev` | Next.js dev server only |
| `npm run ws-server` | WebSocket server only |
| `npm run dev:all` | Both servers concurrently (development) |
| `npm run build` | Production build |
| `npm run start` | Next.js production server |
| `npm run start:all` | Both servers (production) |
| `npm run health-check` | Verify server health |
| `npm run test-websocket` | Test WebSocket connectivity |
| `npm run lint` | Run ESLint |

---

## Troubleshooting

**WebSocket not connecting**
- Confirm the WS server is running on port 8080.
- Check that `NEXT_PUBLIC_BASE_URL` matches the host you're accessing from.

**No audio / STT not working**
- Verify `DEEPGRAM_API_KEY` is valid.
- Ensure your browser has microphone permission.

**Agents not responding**
- Check `GROQ_API_KEY` is set and has remaining quota.

**Code execution failing**
- Set either `ONECOMPILER_ACCESS_TOKEN` or `JUDGE0_RAPIDAPI_KEY`.

**MongoDB / Redis connection errors**
- Run `docker-compose up -d` and confirm containers are healthy: `docker ps`.
