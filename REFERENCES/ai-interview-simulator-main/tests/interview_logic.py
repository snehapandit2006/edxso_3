"""Python port of the pure JS logic (interviewer policy + evaluator aggregation
+ JSON repair) so the adaptive behavior and scoring are unit-tested with no key
and no network. These functions mirror web/src/interviewer.js, evaluator.js, and
util.js 1:1 — keep them in lock-step when the JS changes.
"""
import math
import re


# --------------------------------------------------------------------------- #
#  small helpers (mirror util.js)                                              #
# --------------------------------------------------------------------------- #
def clamp(n, lo, hi):
    return max(lo, min(hi, n))


def round_half_up(n):
    return math.floor(n + 0.5) if n >= 0 else math.ceil(n - 0.5)


def round1(n):
    return round_half_up((n or 0) * 10) / 10.0


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")
    return s or "item"


def coerce_score(v, lo=1, hi=5, dflt=3):
    if isinstance(v, bool):
        return dflt
    if isinstance(v, (int, float)):
        n = float(v)
    else:
        cleaned = re.sub(r"[^0-9.\-]", "", str(v))
        try:
            n = float(cleaned)
        except ValueError:
            return dflt
    if not math.isfinite(n):
        return dflt
    return clamp(round_half_up(n), lo, hi)


# --------------------------------------------------------------------------- #
#  JSON repair (mirror util.js repairJson)                                     #
# --------------------------------------------------------------------------- #
import json


def strip_fences(text):
    if not text:
        return ""
    t = str(text).strip()
    m = re.search(r"```(?:json|JSON)?\s*([\s\S]*?)```", t)
    return m.group(1).strip() if m else t


def extract_json_string(text):
    if not text:
        return ""
    s = str(text)
    start = -1
    for i, ch in enumerate(s):
        if ch in "{[":
            start = i
            break
    if start < 0:
        return ""
    opn = s[start]
    close = "}" if opn == "{" else "]"
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(s)):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            continue
        if ch == opn:
            depth += 1
        elif ch == close:
            depth -= 1
            if depth == 0:
                return s[start:i + 1]
    return s[start:]


def _try(text):
    try:
        return json.loads(text)
    except Exception:
        return None


def _close_truncated(s):
    stack = []
    in_str = False
    esc = False
    for ch in s:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            if stack:
                stack.pop()
    out = s
    if in_str:
        out += '"'
    out = re.sub(r",\s*$", "", out)
    for ch in reversed(stack):
        out += "}" if ch == "{" else "]"
    return out


def repair_json(text):
    if text is None:
        raise ValueError("no content to parse")
    t = strip_fences(text)
    p = _try(t)
    if p is not None:
        return p
    candidate = extract_json_string(t) or t
    p = _try(candidate)
    if p is not None:
        return p
    fixed = candidate
    fixed = fixed.replace("“", '"').replace("”", '"')
    fixed = fixed.replace("‘", "'").replace("’", "'")
    fixed = re.sub(r"//[^\n\r]*", "", fixed)
    fixed = re.sub(r"/\*[\s\S]*?\*/", "", fixed)
    fixed = re.sub(r",(\s*[}\]])", r"\1", fixed)
    p = _try(fixed)
    if p is not None:
        return p
    closed = _close_truncated(fixed)
    p = _try(closed)
    if p is not None:
        return p
    p = _try(re.sub(r",(\s*[}\]])", r"\1", closed))
    if p is not None:
        return p
    raise ValueError("could not repair JSON from model output")


# --------------------------------------------------------------------------- #
#  session derivations                                                         #
# --------------------------------------------------------------------------- #
def competencies(session):
    plan = session.get("plan") or {}
    return plan.get("competencies") or []


def candidate_turns(session):
    return [t for t in session.get("turns", []) if t.get("who") == "candidate"]


def interviewer_turns(session):
    return [t for t in session.get("turns", []) if t.get("who") == "interviewer"]


def asked_count(session):
    return len(interviewer_turns(session))


def last_candidate_turn(session):
    cand = candidate_turns(session)
    return cand[-1] if cand else None


def coverage_map(session):
    cov = {c["id"]: 0 for c in competencies(session)}
    for t in candidate_turns(session):
        ev = t.get("eval")
        if not ev:
            continue
        ids = set()
        if t.get("competencyId"):
            ids.add(t["competencyId"])
        for s in ev.get("scores", []):
            if s.get("competencyId"):
                ids.add(s["competencyId"])
        for cid in ids:
            if cid in cov:
                cov[cid] += 1
    return cov


# --------------------------------------------------------------------------- #
#  evaluator (mirror evaluator.js)                                             #
# --------------------------------------------------------------------------- #
def signal_from_score(score, scale=5):
    pct = score / scale
    if pct >= 0.78:
        return "strong"
    if pct >= 0.56:
        return "adequate"
    return "weak"


def aggregate_competencies(session):
    comps = competencies(session)
    plan = session.get("plan") or {}
    scale = (plan.get("rubric") or {}).get("scale", 5)
    sums = {c["id"]: 0 for c in comps}
    counts = {c["id"]: 0 for c in comps}
    for t in candidate_turns(session):
        ev = t.get("eval")
        if not ev:
            continue
        for s in ev.get("scores", []):
            cid = s.get("competencyId")
            if cid in sums:
                sums[cid] += s.get("score", 0)
                counts[cid] += 1
    per_comp = []
    for c in comps:
        cnt = counts[c["id"]]
        per_comp.append({
            "id": c["id"], "name": c["name"], "weight": c.get("weight", 1),
            "count": cnt,
            "score": round1(sums[c["id"]] / cnt) if cnt else None,
        })
    wsum = 0.0
    w = 0.0
    for p in per_comp:
        if p["score"] is not None:
            wsum += p["score"] * p["weight"]
            w += p["weight"]
    overall = round1(wsum / w) if w else None
    answered = sum(1 for p in per_comp if p["score"] is not None)
    return {"perComp": per_comp, "overall": overall, "answered": answered, "scale": scale}


# --------------------------------------------------------------------------- #
#  interviewer policy (mirror interviewer.js)                                  #
# --------------------------------------------------------------------------- #
DIFF_NUM = {"easy": 1, "medium": 2, "hard": 3}
NUM_DIFF = {1: "easy", 2: "medium", 3: "hard"}


def difficulty_to_num(d):
    return DIFF_NUM.get(str(d or "").lower(), 2)


def num_to_difficulty(n):
    return NUM_DIFF[clamp(round_half_up(n), 1, 3)]


def adapt_difficulty(current, signal):
    n = difficulty_to_num(current)
    if signal == "strong":
        n += 1
    elif signal == "weak":
        n -= 1
    return num_to_difficulty(clamp(n, 1, 3))


def decide_next_move(session):
    comps = competencies(session)
    if not comps:
        return {"mode": "wrapup", "reason": "No competencies planned."}

    asked = asked_count(session)
    max_q = (session.get("config") or {}).get("maxQuestions", 6)
    base_diff = (session.get("config") or {}).get("difficulty", "medium")
    cov = coverage_map(session)

    if asked == 0:
        c = comps[0]
        return {"mode": "opening", "competencyId": c["id"], "competencyName": c["name"],
                "difficulty": base_diff, "reason": "Open with a baseline question."}

    last_turn = last_candidate_turn(session)
    ev = last_turn.get("eval") if last_turn else None
    last_comp_id = last_turn.get("competencyId") if last_turn else None
    cur_diff = session.get("difficulty") or base_diff

    all_covered = all((cov.get(c["id"], 0) >= 1) for c in comps)
    if asked >= max_q or (all_covered and asked >= len(comps)):
        return {"mode": "wrapup",
                "reason": "Question budget reached." if asked >= max_q else "All competencies covered."}

    if ev and last_comp_id and cov.get(last_comp_id, 0) < 2 and ev.get("signal") == "weak":
        comp = next((c for c in comps if c["id"] == last_comp_id), None)
        return {"mode": "followup", "competencyId": last_comp_id,
                "competencyName": comp["name"] if comp else "",
                "difficulty": adapt_difficulty(cur_diff, "weak"),
                "followupOf": last_turn.get("id"),
                "reason": "The last answer was weak here — probe once more, a notch easier."}

    target = comps[0]
    best = float("inf")
    for i, c in enumerate(comps):
        score = cov.get(c["id"], 0) * 100 + i
        if score < best:
            best = score
            target = c
    difficulty = adapt_difficulty(cur_diff, ev.get("signal") if ev else "adequate")
    return {"mode": "new", "competencyId": target["id"], "competencyName": target["name"],
            "difficulty": difficulty,
            "reason": "Strong answer — advance and raise the difficulty."
            if (ev and ev.get("signal") == "strong") else "Advance to the least-covered competency."}
