#!/usr/bin/env python3
"""
AI Interview Simulator - local backend.

A *single-file*, pure Python standard-library server. It does two jobs:

  1. Serves the static frontend in ``web/`` (so ES modules load over http://,
     avoiding the file:// CORS restrictions that break ``<script type=module>``).

  2. Acts as a thin, authenticated **proxy** to whatever LLM provider the user
     picked in the browser:

        POST /api/chat      -> forward an OpenAI-compatible chat completion
        POST /api/validate  -> a tiny chat call used to test an API key

     The browser sends the provider base URL + API key + model with every
     request. The key travels only to *this local server* and on to the chosen
     provider. It is **never written to disk and never logged.**

Why a proxy at all? Provider endpoints do not send permissive CORS headers, so a
browser cannot call them directly. Routing through localhost sidesteps that and
keeps the key off any third-party origin except the provider itself.

No pip packages. Works on Python 3.8+.

Run:
    python server.py            # serves on http://127.0.0.1:8000
    python server.py --port 8011
    SIM_MOCK=1 python server.py   # force the offline mock provider

Mock provider (no key, no network): set ``SIM_MOCK=1`` in the environment, or
have the browser send a provider whose base URL begins with ``mock`` or whose
key is the literal ``mock``. The server then synthesizes canned, schema-valid
interview JSON (plan / question / evaluation / report) so the whole adaptive
interview runs offline for demos and tests.
"""

import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(ROOT_DIR, "web")

# Upstream request timeout (seconds). Generous: evaluation/report can be slow.
UPSTREAM_TIMEOUT = float(os.environ.get("SIM_TIMEOUT", "120"))
# Reject oversized request bodies (defensive).
MAX_BODY_BYTES = 4 * 1024 * 1024

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".ico": "image/x-icon",
    ".map": "application/json; charset=utf-8",
    ".woff2": "font/woff2",
}


# --------------------------------------------------------------------------- #
#  Mock provider  (offline, no key, no network)                               #
#                                                                             #
#  The frontend tags every prompt with an ``Action:`` marker and a handful of #
#  ``Marker: """value"""`` fields. The mock parses those and synthesizes a    #
#  schema-valid JSON payload for each of the four call shapes the app makes:  #
#    plan      -> competencies + rubric + seed questions                      #
#    question  -> the next adaptive question text + rationale                 #
#    evaluate  -> per-competency scores + signal for one answer               #
#    report    -> narrative strengths/improvements + model answers            #
# --------------------------------------------------------------------------- #
def _strip(text):
    return (text or "").strip()


def _find_marker(text, marker):
    """Pull the value after e.g. ``Role: \"\"\"...\"\"\"`` out of a prompt."""
    if not text:
        return ""
    m = re.search(marker + r'\s*[:=]?\s*"""(.*?)"""', text, re.DOTALL | re.IGNORECASE)
    if m:
        return _strip(m.group(1))
    m = re.search(marker + r"\s*[:=]\s*(.+)", text, re.IGNORECASE)
    return _strip(m.group(1)) if m else ""


def _concat_user_text(messages):
    parts = []
    for msg in messages or []:
        if isinstance(msg, dict) and msg.get("role") in ("user", "system"):
            content = msg.get("content")
            if isinstance(content, str):
                parts.append(content)
    return "\n".join(parts)


def _slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s or "competency"


def _hscore(*parts):
    """Deterministic pseudo-score in [0,1] from a hash of the parts."""
    h = hashlib.sha1("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def _split_list(text):
    if not text:
        return []
    items = re.split(r"[;,\n]+", text)
    return [i.strip() for i in items if i.strip()]


_DEFAULT_COMPETENCIES = [
    ("Problem Solving", "Breaks ambiguous problems into tractable steps and reasons about trade-offs."),
    ("Technical Depth", "Demonstrates correct, detailed knowledge of the core craft for the role."),
    ("Communication", "Explains thinking clearly, structures answers, and checks for shared understanding."),
    ("Domain Judgment", "Applies practical judgment, prioritization, and awareness of real-world constraints."),
    ("Collaboration & Ownership", "Shows how they work with others, handle feedback, and drive outcomes."),
]


def _mock_competencies(role, focus):
    """Blend role-flavored defaults with any user focus areas → 4-6 competencies."""
    comps = []
    seen = set()

    def add(name, desc):
        key = _slug(name)
        if key in seen or not name:
            return
        seen.add(key)
        comps.append({"id": key, "name": name, "description": desc,
                      "weight": 1.0})

    for fa in focus[:3]:
        add(fa, "Targeted focus area requested for this interview: %s." % fa)
    for name, desc in _DEFAULT_COMPETENCIES:
        if len(comps) >= 5:
            break
        add(name, desc)
    if len(comps) < 4:
        add("Adaptability", "Responds well to follow-ups and adjusts under increasing difficulty.")
    return comps[:6]


def _mock_plan(text):
    role = _find_marker(text, "Role") or "the role"
    level = _find_marker(text, "Level") or "mid"
    style = _find_marker(text, "Style") or "balanced"
    difficulty = _find_marker(text, "Difficulty") or "medium"
    focus = _split_list(_find_marker(text, "Focus"))
    comps = _mock_competencies(role, focus)

    seeds = []
    openers = [
        "To start, tell me about a recent project where %s mattered, and what you owned.",
        "Walk me through how you think about %s in your day-to-day work.",
        "Give me a concrete example that shows your strength in %s.",
        "How would you approach a hard problem that hinges on %s?",
        "What does excellent %s look like to you, and where do you fall short?",
        "Describe a time %s was tested under pressure. What did you do?",
    ]
    for i, c in enumerate(comps):
        seeds.append({
            "competency": c["name"],
            "text": openers[i % len(openers)] % c["name"].lower(),
            "difficulty": difficulty,
        })

    plan = {
        "competencies": comps,
        "rubric": {
            "scale": 5,
            "levels": [
                {"score": 1, "label": "Poor", "descriptor": "Inaccurate, vague, or off-topic; no supporting reasoning."},
                {"score": 2, "label": "Weak", "descriptor": "Partly relevant but shallow, with notable gaps or errors."},
                {"score": 3, "label": "Adequate", "descriptor": "Correct and reasonable; covers the basics with some structure."},
                {"score": 4, "label": "Strong", "descriptor": "Clear, well-structured, with depth, trade-offs, and concrete detail."},
                {"score": 5, "label": "Exceptional", "descriptor": "Insightful and complete; anticipates edge cases and second-order effects."},
            ],
            "note": "Score each answer 1-5 per competency for a %s candidate, interviewing in a %s style at %s difficulty." % (level, style, difficulty),
        },
        "seedQuestions": seeds,
        "summary": "A %s-style mock interview for a %s %s, probing %d competencies at %s difficulty." % (
            style, level, role, len(comps), difficulty),
    }
    return plan


_FOLLOWUPS = [
    "You touched on that — can you go one level deeper on the hardest trade-off you faced?",
    "Interesting. Can you make that concrete with specific numbers, tools, or outcomes?",
    "Let's push on that: what would you do differently if the constraints doubled?",
    "What was the failure mode there, and how did you detect it?",
    "Who disagreed with your approach, and how did you resolve it?",
]
_NEW_TOPIC = [
    "Let's switch gears to %s. %s",
    "Now I'd like to focus on %s. %s",
    "Changing topics — on %s: %s",
]
_BY_DIFFICULTY = {
    "easy": "At a high level, walk me through your approach.",
    "medium": "Talk me through your reasoning, including the key trade-offs.",
    "hard": "Go deep: cover edge cases, failure modes, and how you'd validate it at scale.",
}


def _mock_question(text):
    role = _find_marker(text, "Role") or "the role"
    competency = _find_marker(text, "Competency") or "the topic"
    difficulty = (_find_marker(text, "Difficulty") or "medium").lower()
    mode = (_find_marker(text, "Mode") or "new").lower()
    prev_a = _find_marker(text, "PreviousAnswer")
    tail = _BY_DIFFICULTY.get(difficulty, _BY_DIFFICULTY["medium"])

    if mode == "followup":
        idx = int(_hscore(competency, prev_a, difficulty) * len(_FOLLOWUPS)) % len(_FOLLOWUPS)
        question = _FOLLOWUPS[idx]
        rationale = "Drilling into %s because the previous answer left room to probe depth." % competency
    elif mode == "opening":
        question = ("Thanks for joining. To open, tell me about your experience with %s as it relates to %s, "
                    "and %s") % (competency.lower(), role, tail[0].lower() + tail[1:])
        rationale = "Opening on %s to establish a baseline." % competency
    else:
        tmpl = _NEW_TOPIC[int(_hscore(competency, role) * len(_NEW_TOPIC)) % len(_NEW_TOPIC)]
        core = "How do you approach %s, and %s" % (competency.lower(), tail[0].lower() + tail[1:])
        question = tmpl % (competency, core)
        rationale = "Advancing to %s to broaden coverage at %s difficulty." % (competency, difficulty)

    return {"question": question, "rationale": rationale, "difficulty": difficulty}


_SIGNAL_HIGHLIGHT = {
    "strong": "Structured, specific, and showed real depth with concrete detail.",
    "adequate": "Covered the fundamentals correctly with reasonable structure.",
    "weak": "On topic but thin — short on specifics and missing key trade-offs.",
}
_SIGNAL_GAP = {
    "strong": "Could still quantify impact or address one more edge case.",
    "adequate": "Add concrete examples, numbers, and the trade-offs you weighed.",
    "weak": "Needs a clear structure, concrete examples, and the 'why' behind choices.",
}


def _mock_evaluate(text):
    competency = _find_marker(text, "Competency") or "Problem Solving"
    secondary = _find_marker(text, "Secondary") or "Communication"
    answer = _find_marker(text, "Answer") or ""
    question = _find_marker(text, "Question") or ""

    # Deterministic-but-varied: longer, fuller answers score higher; the
    # competency name perturbs the baseline so the radar isn't a flat shape.
    length_bonus = min(1.6, len(answer) / 220.0)
    base = 1.8 + 2.6 * _hscore(competency, question)
    raw = base + length_bonus
    if not answer.strip():
        raw = 1.0
    primary = max(1, min(5, int(round(raw))))

    sec_raw = 1.6 + 2.4 * _hscore(secondary, answer[:40]) + min(1.3, len(answer) / 260.0)
    sec = max(1, min(5, int(round(sec_raw))))

    if primary >= 4:
        signal = "strong"
    elif primary >= 3:
        signal = "adequate"
    else:
        signal = "weak"

    scores = [
        {"competency": competency, "score": primary,
         "rationale": "%s On %s, the answer scored %d/5." % (_SIGNAL_HIGHLIGHT[signal], competency, primary)},
    ]
    if secondary and _slug(secondary) != _slug(competency):
        scores.append({"competency": secondary, "score": sec,
                       "rationale": "Communication around the answer scored %d/5." % sec})

    return {
        "scores": scores,
        "overall": primary,
        "signal": signal,
        "highlight": _SIGNAL_HIGHLIGHT[signal],
        "gap": _SIGNAL_GAP[signal],
    }


def _mock_report(text):
    role = _find_marker(text, "Role") or "the candidate"
    comps = _split_list(_find_marker(text, "Competencies"))
    if not comps:
        comps = [c[0] for c in _DEFAULT_COMPETENCIES[:4]]

    # The frontend passes "Name: score" lines under a Scores marker.
    scored = []
    scores_blob = _find_marker(text, "Scores")
    for line in _split_list(scores_blob):
        m = re.match(r"(.+?)\s*[:=]\s*([0-9.]+)", line)
        if m:
            scored.append((m.group(1).strip(), float(m.group(2))))
    if not scored:
        scored = [(c, 3.0 + _hscore(c, role) * 1.6) for c in comps]
    scored.sort(key=lambda x: x[1], reverse=True)

    top = [c for c, _ in scored[:2]]
    low = [c for c, _ in scored[-2:]]
    avg = sum(s for _, s in scored) / max(1, len(scored))

    strengths = [
        "Strongest signal in **%s** — answers here were the most structured and concrete." % top[0],
        "Solid command of **%s**, with reasoning that held up under follow-up." % (top[1] if len(top) > 1 else top[0]),
        "Stayed coherent as difficulty increased, a good sign of genuine understanding.",
    ]
    improvements = [
        "Deepen **%s**: lead with a crisp structure, then back it with specific examples and numbers." % low[-1],
        "On **%s**, name the trade-offs explicitly and explain *why* you chose one path." % (low[0] if low else comps[0]),
        "Tighten openings — state the headline answer first, then the supporting detail.",
    ]

    model_answers = []
    for c, sc in scored:
        model_answers.append({
            "competency": c,
            "answer": ("A strong answer on %s opens with a one-line thesis, then walks through the approach with a "
                       "concrete example, names the key trade-offs and how you weighed them, and closes with how you'd "
                       "validate the result and what you'd watch for at scale.") % c.lower(),
        })

    verdict = "Lean hire" if avg >= 3.5 else ("Borderline" if avg >= 2.6 else "More practice needed")
    return {
        "summary": ("Across %d competencies, %s presented as a %s candidate (avg %.1f/5). The interview probed "
                    "depth with adaptive follow-ups; the picture below shows where the signal was strongest and "
                    "where to invest next.") % (len(scored), role, verdict.lower(), avg),
        "strengths": strengths,
        "improvements": improvements,
        "modelAnswers": model_answers,
        "verdict": verdict,
    }


def mock_completion(payload):
    """Return an OpenAI-shaped chat completion whose content is interview JSON."""
    messages = payload.get("messages", [])
    text = _concat_user_text(messages)
    action = _find_marker(text, "Action").lower()

    if "plan" in action:
        obj = _mock_plan(text)
    elif "question" in action:
        obj = _mock_question(text)
    elif "eval" in action:
        obj = _mock_evaluate(text)
    elif "report" in action:
        obj = _mock_report(text)
    else:
        # Fallback: a generic question so the pipeline never hard-fails.
        obj = _mock_question(text)

    content = json.dumps(obj, ensure_ascii=False)
    import time
    return {
        "id": "mock-" + str(int(time.time() * 1000)),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": payload.get("model", "mock-model"),
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": content},
            "finish_reason": "stop",
        }],
        "usage": {
            "prompt_tokens": max(1, len(text) // 4),
            "completion_tokens": max(1, len(content) // 4),
            "total_tokens": max(2, (len(text) + len(content)) // 4),
        },
        "_mock": True,
    }


def is_mock(base_url, api_key):
    if os.environ.get("SIM_MOCK"):
        return True
    if (base_url or "").strip().lower().startswith("mock"):
        return True
    if (api_key or "").strip().lower() == "mock":
        return True
    return False


# --------------------------------------------------------------------------- #
#  Error mapping                                                              #
# --------------------------------------------------------------------------- #
def classify_status(status, body_text):
    """Map an upstream HTTP status (+body) onto a stable error ``type``."""
    body_l = (body_text or "").lower()
    if status in (401, 403):
        return "invalid_key"
    if status == 402:
        return "balance"
    if status == 404:
        return "model_unavailable"
    if status == 408:
        return "timeout"
    if status == 429:
        if any(k in body_l for k in ("insufficient", "quota", "balance", "exceeded your current",
                                     "billing", "credit")):
            return "balance"
        return "rate_limit"
    if status == 400:
        if "model" in body_l and ("not" in body_l or "exist" in body_l or "invalid" in body_l):
            return "model_unavailable"
        return "bad_request"
    if 500 <= status < 600:
        return "upstream_error"
    return "http_error"


def upstream_endpoint(base_url):
    """OpenAI-compatible convention: ``{base}/chat/completions``."""
    return base_url.rstrip("/") + "/chat/completions"


# --------------------------------------------------------------------------- #
#  HTTP handler                                                               #
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "InterviewSim/1.0"
    protocol_version = "HTTP/1.1"

    # ---- logging: deliberately minimal; NEVER log bodies or headers -------- #
    def log_message(self, fmt, *args):  # noqa: A003
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    # ---- small response helpers ------------------------------------------- #
    def _send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_bytes(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except (TypeError, ValueError):
            length = 0
        if length <= 0:
            return b""
        if length > MAX_BODY_BYTES:
            raise ValueError("request body too large")
        return self.rfile.read(length)

    # ---- routing ---------------------------------------------------------- #
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/api/health", "/healthz"):
            return self._send_json({"ok": True, "mock": bool(os.environ.get("SIM_MOCK"))})
        return self.serve_static(path)

    def do_HEAD(self):
        self.serve_static(self.path.split("?", 1)[0])

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            raw = self._read_body()
        except ValueError as exc:
            return self._send_json({"error": {"type": "bad_request", "message": str(exc)}}, 413)
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except (ValueError, UnicodeDecodeError):
            return self._send_json({"error": {"type": "bad_request", "message": "invalid JSON body"}}, 400)

        if path == "/api/chat":
            return self.handle_chat(payload, validate=False)
        if path == "/api/validate":
            return self.handle_chat(payload, validate=True)
        return self._send_json({"error": {"type": "not_found", "message": "unknown endpoint"}}, 404)

    # ---- static files ----------------------------------------------------- #
    def serve_static(self, url_path):
        rel = url_path
        if rel == "/" or rel == "":
            rel = "/index.html"
        rel = posixpath.normpath(rel).lstrip("/")
        # Sample data lives in repo/samples/ (single source of truth, also used
        # by the tests). Serve them under /samples/* without copying into web/.
        if rel == "samples" or rel.startswith("samples/"):
            base = ROOT_DIR
        else:
            base = WEB_DIR
        full = os.path.join(base, *rel.split("/"))
        full = os.path.abspath(full)
        if not full.startswith(os.path.abspath(base)):
            return self._send_json({"error": {"type": "forbidden", "message": "path traversal"}}, 403)
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            return self._send_json({"error": {"type": "not_found", "message": "no such file"}}, 404)
        ext = os.path.splitext(full)[1].lower()
        ctype = CONTENT_TYPES.get(ext, "application/octet-stream")
        try:
            with open(full, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            return self._send_json({"error": {"type": "io_error", "message": str(exc)}}, 500)
        return self._send_bytes(data, ctype)

    # ---- chat / validate proxy ------------------------------------------- #
    def handle_chat(self, payload, validate):
        base_url = _strip(payload.get("baseUrl") or payload.get("base_url"))
        api_key = payload.get("apiKey") or payload.get("api_key") or ""
        model = _strip(payload.get("model"))
        messages = payload.get("messages")

        # ---------- mock branch: no key, no network ----------
        if is_mock(base_url, api_key):
            if validate:
                return self._send_json({"ok": True, "mock": True, "model": model or "mock-model",
                                        "message": "Mock provider ready (offline)."})
            comp = mock_completion(payload)
            return self._send_json(comp, 200)

        # ---------- real branch: validate inputs ----------
        # NOTE: provider/validation errors are returned as HTTP 200 with a typed
        # {"error": {...}} envelope (the real status is kept inside err["status"]).
        # The browser client checks `data.error` regardless of HTTP status, and
        # this keeps the browser console clean (no "Failed to load resource" noise)
        # even when a provider rejects the key or the network is down.
        if not base_url:
            return self._send_json({"error": {"type": "bad_request", "message": "missing baseUrl", "status": 400}})
        if not api_key:
            return self._send_json({"error": {"type": "invalid_key", "message": "missing API key", "status": 400}})
        if not model:
            return self._send_json({"error": {"type": "bad_request", "message": "missing model", "status": 400}})

        if validate:
            body = {
                "model": model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 1,
                "temperature": 0,
            }
        else:
            if not isinstance(messages, list) or not messages:
                return self._send_json({"error": {"type": "bad_request", "message": "missing messages", "status": 400}})
            body = {"model": model, "messages": messages}
            for k in ("temperature", "max_tokens", "top_p", "response_format", "stream"):
                if k in payload and payload[k] is not None:
                    body[k] = payload[k]
            body["stream"] = False  # this proxy returns a single JSON blob

        status, resp_obj, err = self._call_upstream(base_url, api_key, body)
        if err is not None:
            # HTTP 200 + typed envelope (see note above). err["status"] carries the
            # upstream status (0 for network/timeout) for debugging.
            return self._send_json({"error": err})

        if validate:
            usage = resp_obj.get("usage") if isinstance(resp_obj, dict) else None
            return self._send_json({"ok": True, "model": model, "usage": usage,
                                    "message": "Key validated."})
        return self._send_json(resp_obj, status)

    def _call_upstream(self, base_url, api_key, body):
        """Returns (status, parsed_json_or_None, error_dict_or_None)."""
        url = upstream_endpoint(base_url)
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", "Bearer " + api_key)
        req.add_header("Accept", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT) as resp:
                status = resp.getcode()
                raw = resp.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except ValueError:
                return status, None, {"type": "bad_response", "status": status,
                                      "message": "provider returned non-JSON response",
                                      "providerMessage": raw[:500]}
            return status, parsed, None
        except urllib.error.HTTPError as exc:
            raw = ""
            try:
                raw = exc.read().decode("utf-8", "replace")
            except Exception:  # noqa: BLE001
                pass
            etype = classify_status(exc.code, raw)
            provider_msg = raw[:800]
            try:
                pj = json.loads(raw)
                if isinstance(pj, dict):
                    err = pj.get("error")
                    if isinstance(err, dict) and err.get("message"):
                        provider_msg = err["message"]
                    elif isinstance(err, str):
                        provider_msg = err
            except ValueError:
                pass
            return exc.code, None, {"type": etype, "status": exc.code,
                                    "message": _friendly(etype), "providerMessage": provider_msg}
        except urllib.error.URLError as exc:
            reason = str(getattr(exc, "reason", exc))
            etype = "timeout" if "timed out" in reason.lower() else "network"
            return 0, None, {"type": etype, "status": 0,
                             "message": _friendly(etype), "providerMessage": reason}
        except TimeoutError:
            return 0, None, {"type": "timeout", "status": 0,
                             "message": _friendly("timeout"), "providerMessage": "request timed out"}


def _friendly(etype):
    return {
        "invalid_key": "API key was rejected (unauthorized).",
        "balance": "Account balance or quota exhausted.",
        "rate_limit": "Rate limited by the provider. Slow down and retry.",
        "model_unavailable": "The requested model is not available on this provider.",
        "timeout": "The provider took too long to respond (timeout).",
        "network": "Could not reach the provider (network failure).",
        "bad_request": "The provider rejected the request.",
        "bad_response": "The provider returned an unexpected response.",
        "upstream_error": "The provider had a server error. Try again shortly.",
        "http_error": "The provider returned an error.",
    }.get(etype, "Request failed.")


# --------------------------------------------------------------------------- #
#  Entry point                                                                #
# --------------------------------------------------------------------------- #
def build_server(host, port):
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    return httpd


def main(argv=None):
    parser = argparse.ArgumentParser(description="AI Interview Simulator local server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("SIM_PORT", "8000")))
    parser.add_argument("--host", default=os.environ.get("SIM_HOST", "127.0.0.1"))
    args = parser.parse_args(argv)

    httpd = build_server(args.host, args.port)
    mock = " (MOCK provider forced)" if os.environ.get("SIM_MOCK") else ""
    print("AI Interview Simulator")
    print("  serving %s" % WEB_DIR)
    print("  open    http://%s:%d/%s" % (args.host, args.port, mock))
    print("  Ctrl-C to stop")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
