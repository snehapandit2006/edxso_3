// interviewer.js — Subsystem 2: Adaptive Interviewer.
//
// The agentic loop. After each scored answer it DECIDES the next move with a
// deterministic, testable policy (decideNextMove):
//   * follow up when the last answer was weak and that competency is under-probed,
//   * advance to the least-covered competency otherwise,
//   * wrap up when coverage is complete or the question budget is spent,
//   * and adjust difficulty up after strong answers, down after weak ones.
// It then makes ONE constrained-JSON model call to phrase the chosen question.
//
// The decision rules here are mirrored verbatim in tests/interview_logic.py so
// the adaptive behavior is unit-tested without a key or network.

import { repairJson, clamp } from './util.js';
import {
  competencies, competencyById, askedCount, coverageMap,
  lastCandidateTurn, interviewerTurns,
} from './session.js';

const DIFF_NUM = { easy: 1, medium: 2, hard: 3 };
const NUM_DIFF = { 1: 'easy', 2: 'medium', 3: 'hard' };

export function difficultyToNum(d) { return DIFF_NUM[String(d || '').toLowerCase()] || 2; }
export function numToDifficulty(n) { return NUM_DIFF[clamp(Math.round(n), 1, 3)]; }

// Adapt difficulty from the last answer's signal.
export function adaptDifficulty(current, signal) {
  let n = difficultyToNum(current);
  if (signal === 'strong') n += 1;
  else if (signal === 'weak') n -= 1;
  return numToDifficulty(clamp(n, 1, 3));
}

// Pure adaptive policy: Session -> move.
//   move = { mode:'opening'|'followup'|'new'|'wrapup',
//            competencyId?, competencyName?, difficulty?, followupOf?, reason }
export function decideNextMove(session) {
  const comps = competencies(session);
  if (!comps.length) return { mode: 'wrapup', reason: 'No competencies planned.' };

  const asked = askedCount(session);
  const maxQ = (session.config && session.config.maxQuestions) || 6;
  const baseDiff = (session.config && session.config.difficulty) || 'medium';
  const cov = coverageMap(session);

  // 1) Opening question.
  if (asked === 0) {
    const c = comps[0];
    return { mode: 'opening', competencyId: c.id, competencyName: c.name,
             difficulty: baseDiff, reason: 'Open with a baseline question.' };
  }

  const lastTurn = lastCandidateTurn(session);
  const ev = lastTurn && lastTurn.eval ? lastTurn.eval : null;
  const lastCompId = lastTurn ? lastTurn.competencyId : null;
  const curDiff = session.difficulty || baseDiff;

  // 2) Termination: budget spent, or every competency probed at least once
  //    and we've asked at least one question per competency.
  const allCovered = comps.every((c) => (cov[c.id] || 0) >= 1);
  if (asked >= maxQ || (allCovered && asked >= comps.length)) {
    return { mode: 'wrapup',
             reason: asked >= maxQ ? 'Question budget reached.' : 'All competencies covered.' };
  }

  // 3) Follow-up: last answer was weak on a competency probed fewer than twice.
  if (ev && lastCompId && (cov[lastCompId] || 0) < 2 && ev.signal === 'weak') {
    const c = competencyById(session, lastCompId);
    return {
      mode: 'followup',
      competencyId: lastCompId,
      competencyName: c ? c.name : '',
      difficulty: adaptDifficulty(curDiff, 'weak'),
      followupOf: lastTurn.id,
      reason: 'The last answer was weak here — probe once more, a notch easier.',
    };
  }

  // 4) Advance to the least-covered competency (ties broken by plan order).
  let target = comps[0];
  let best = Infinity;
  comps.forEach((c, i) => {
    const score = (cov[c.id] || 0) * 100 + i; // coverage dominates, order tie-breaks
    if (score < best) { best = score; target = c; }
  });
  const difficulty = adaptDifficulty(curDiff, ev ? ev.signal : 'adequate');
  return {
    mode: 'new',
    competencyId: target.id,
    competencyName: target.name,
    difficulty,
    reason: ev && ev.signal === 'strong'
      ? 'Strong answer — advance and raise the difficulty.'
      : 'Advance to the least-covered competency.',
  };
}

// --------------------------------------------------------------------------- //
//  Question phrasing (one model call)                                         //
// --------------------------------------------------------------------------- //
const Q_SCHEMA = `Return ONLY a JSON object (no prose, no fences):
{ "question": "the question to ask, one or two sentences", "rationale": "why you are asking it now (for the interviewer's notes)" }`;

export function buildQuestionMessages(session, move) {
  const cfg = session.config;
  const comp = competencyById(session, move.competencyId);
  const compName = move.competencyName || (comp && comp.name) || 'the role';
  const compDesc = comp ? comp.description : '';
  let prevQ = '';
  let prevA = '';
  if (move.mode === 'followup' && move.followupOf) {
    const lt = lastCandidateTurn(session);
    if (lt) prevA = lt.text;
    const iv = interviewerTurns(session);
    if (iv.length) prevQ = iv[iv.length - 1].text;
  }

  const system = `You are a sharp, fair ${cfg.style} interviewer for a ${cfg.level} ${cfg.role || 'candidate'}. `
    + 'Ask ONE focused question at a time. Be specific and professional; never answer for the candidate. '
    + Q_SCHEMA;

  const user = `Action: question
Role: """${cfg.role || 'General role'}"""
Level: """${cfg.level}"""
Competency: """${compName}"""
CompetencyFocus: """${compDesc}"""
Difficulty: """${move.difficulty || cfg.difficulty}"""
Mode: """${move.mode}"""
PreviousQuestion: """${prevQ}"""
PreviousAnswer: """${prevA}"""

Write the next interview question.`;
  return [
    { role: 'system', content: system },
    { role: 'user', content: user },
  ];
}

function fallbackQuestion(session, move) {
  const comp = competencyById(session, move.competencyId);
  const name = (move.competencyName || (comp && comp.name) || 'this area').toLowerCase();
  if (move.mode === 'followup') {
    return { question: 'Can you go a level deeper there — what was the hardest trade-off, and how did you handle it?',
             rationale: 'Probe depth on the previous answer.' };
  }
  if (move.mode === 'opening') {
    return { question: `To start, tell me about your experience with ${name} and a concrete example you're proud of.`,
             rationale: 'Establish a baseline.' };
  }
  return { question: `Let's talk about ${name}. Walk me through how you approach it, including the key trade-offs.`,
           rationale: 'Advance coverage.' };
}

// generateQuestion(session, move, chat, { signal, onUsage }) -> { question, rationale }
export async function generateQuestion(session, move, chat, { signal, onUsage } = {}) {
  const messages = buildQuestionMessages(session, move);
  let content;
  try {
    const res = await chat(messages, { temperature: 0.7, maxTokens: 500, signal, jsonMode: true });
    if (onUsage) onUsage(res.usage);
    content = res.content;
  } catch (err) {
    if (err && (err.name === 'AbortError' || err.kind)) throw err;
    return fallbackQuestion(session, move);
  }
  try {
    const obj = repairJson(content);
    const question = String(obj.question || obj.text || '').trim();
    if (!question) return fallbackQuestion(session, move);
    return { question, rationale: String(obj.rationale || '').trim() };
  } catch (_e) {
    return fallbackQuestion(session, move);
  }
}

// Convenience: decide + phrase in one call.
export async function nextQuestion(session, chat, opts = {}) {
  const move = decideNextMove(session);
  if (move.mode === 'wrapup') return { move, question: null, rationale: move.reason };
  const q = await generateQuestion(session, move, chat, opts);
  return { move, question: q.question, rationale: q.rationale };
}
