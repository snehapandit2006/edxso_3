// evaluator.js — Subsystem 3: Answer Evaluator.
//
// Scores one answer against the rubric, per competency, with a short rationale
// (constrained JSON), and maintains the running per-competency estimates that
// drive the live meter and the final radar. Scoring + aggregation are pure and
// mirrored in tests/interview_logic.py.

import { repairJson, clamp, coerceScore, round1, slug } from './util.js';
import { competencyById, competencies, candidateTurns } from './session.js';

export function signalFromScore(score, scale = 5) {
  const pct = score / scale;
  if (pct >= 0.78) return 'strong';     // ~4+/5
  if (pct >= 0.56) return 'adequate';   // ~3/5
  return 'weak';
}

const EVAL_SCHEMA = `Return ONLY a JSON object (no prose, no fences):
{
  "scores": [ { "competency": "exact competency name", "score": 1-5, "rationale": "one specific sentence" } ],
  "overall": 1-5,
  "signal": "strong|adequate|weak",
  "highlight": "the single best thing about the answer",
  "gap": "the most important thing to improve"
}`;

export function buildEvalMessages(session, ctx) {
  // ctx = { question, answer, primaryName, secondaryName }
  const rubricNote = (session.plan && session.plan.rubric && session.plan.rubric.note) || 'Score 1-5.';
  const system = 'You are a rigorous, fair interview evaluator. Score strictly against the rubric and justify each '
    + 'score with specifics from the answer. ' + EVAL_SCHEMA;
  const user = `Action: evaluate
Rubric: """${rubricNote}"""
Question: """${ctx.question || ''}"""
Competency: """${ctx.primaryName || ''}"""
Secondary: """${ctx.secondaryName || 'Communication'}"""
Answer: """${String(ctx.answer || '').slice(0, 4000)}"""

Score the answer on the primary competency (and Communication), then give the overall signal.`;
  return [
    { role: 'system', content: system },
    { role: 'user', content: user },
  ];
}

// Map model scores (keyed by competency NAME) back onto competency ids.
export function normalizeEval(raw, session, ctx) {
  const scale = (session.plan && session.plan.rubric && session.plan.rubric.scale) || 5;
  const byName = new Map(competencies(session).map((c) => [slug(c.name), c]));
  const scores = [];
  const seen = new Set();
  const rawScores = Array.isArray(raw && raw.scores) ? raw.scores : [];
  for (const s of rawScores) {
    if (!s) continue;
    const name = String(s.competency || s.name || '').trim();
    const comp = byName.get(slug(name));
    const id = comp ? comp.id : (ctx.primaryId || slug(name));
    if (seen.has(id)) continue;
    seen.add(id);
    scores.push({
      competencyId: id,
      competency: comp ? comp.name : (name || ctx.primaryName || 'Overall'),
      score: coerceScore(s.score, 1, scale, 3),
      rationale: String(s.rationale || s.reason || '').trim(),
    });
  }
  // Guarantee at least the primary competency is scored.
  if (!scores.some((s) => s.competencyId === ctx.primaryId) && ctx.primaryId) {
    scores.unshift({
      competencyId: ctx.primaryId,
      competency: ctx.primaryName || 'Overall',
      score: coerceScore(raw && raw.overall, 1, scale, 3),
      rationale: String((raw && raw.highlight) || '').trim(),
    });
  }

  const overall = Number.isFinite(raw && raw.overall)
    ? coerceScore(raw.overall, 1, scale, 3)
    : Math.round(scores.reduce((a, s) => a + s.score, 0) / Math.max(1, scores.length));
  let signal = String(raw && raw.signal || '').toLowerCase();
  if (!['strong', 'adequate', 'weak'].includes(signal)) signal = signalFromScore(overall, scale);

  return {
    scores,
    overall,
    signal,
    highlight: String((raw && raw.highlight) || '').trim(),
    gap: String((raw && raw.gap) || '').trim(),
  };
}

// Deterministic fallback if the model fails — keeps the loop alive.
function fallbackEval(session, ctx) {
  const scale = (session.plan && session.plan.rubric && session.plan.rubric.scale) || 5;
  const answer = String(ctx.answer || '');
  const len = answer.trim().length;
  let score = 3;
  if (len === 0) score = 1;
  else if (len < 60) score = 2;
  else if (len > 320) score = 4;
  score = clamp(score, 1, scale);
  const signal = signalFromScore(score, scale);
  return {
    scores: [{
      competencyId: ctx.primaryId, competency: ctx.primaryName || 'Overall', score,
      rationale: len ? 'Scored heuristically (evaluator offline fallback).' : 'No answer was provided.',
    }],
    overall: score,
    signal,
    highlight: len ? 'On topic.' : '',
    gap: len < 120 ? 'Add structure, concrete examples, and the trade-offs you weighed.' : 'Quantify the impact.',
  };
}

// evaluateAnswer(session, ctx, chat, { signal, onUsage }) -> eval object
//   ctx = { question, answer, primaryId, primaryName, secondaryName }
export async function evaluateAnswer(session, ctx, chat, { signal, onUsage } = {}) {
  const messages = buildEvalMessages(session, ctx);
  let content;
  try {
    const res = await chat(messages, { temperature: 0.2, maxTokens: 700, signal, jsonMode: true });
    if (onUsage) onUsage(res.usage);
    content = res.content;
  } catch (err) {
    if (err && (err.name === 'AbortError' || err.kind)) throw err;
    return fallbackEval(session, ctx);
  }
  try {
    return normalizeEval(repairJson(content), session, ctx);
  } catch (_e) {
    return fallbackEval(session, ctx);
  }
}

// --------------------------------------------------------------------------- //
//  Running competency estimates (drives the live meter + the radar)           //
// --------------------------------------------------------------------------- //
// aggregateCompetencies(session) ->
//   { perComp:[{id,name,score,count,weight}], overall, answered, scale }
export function aggregateCompetencies(session) {
  const comps = competencies(session);
  const scale = (session.plan && session.plan.rubric && session.plan.rubric.scale) || 5;
  const sums = {};
  const counts = {};
  for (const c of comps) { sums[c.id] = 0; counts[c.id] = 0; }

  for (const t of candidateTurns(session)) {
    if (!t.eval) continue;
    for (const s of (t.eval.scores || [])) {
      if (s.competencyId in sums) {
        sums[s.competencyId] += s.score;
        counts[s.competencyId] += 1;
      }
    }
  }

  const perComp = comps.map((c) => ({
    id: c.id,
    name: c.name,
    weight: c.weight || 1,
    count: counts[c.id] || 0,
    score: counts[c.id] ? round1(sums[c.id] / counts[c.id]) : null,
  }));

  // Weighted overall across answered competencies only.
  let wsum = 0;
  let w = 0;
  for (const p of perComp) {
    if (p.score != null) { wsum += p.score * p.weight; w += p.weight; }
  }
  const overall = w ? round1(wsum / w) : null;
  const answered = perComp.filter((p) => p.score != null).length;
  return { perComp, overall, answered, scale };
}
