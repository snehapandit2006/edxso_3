// session.js — the shared session data model + local persistence.
//
// Every subsystem (designer, interviewer, evaluator, report) reads and writes
// this one object. Nothing here calls a provider or touches anything but
// localStorage, so it is pure and testable.
//
//   Config  { role, level, style, focus[], difficulty, maxQuestions, providerId }
//   Turn    { id, who:'interviewer'|'candidate', text, mode?, competencyId?,
//             difficulty?, eval?, ts }
//   Rubric  { scale, levels[], note }
//   Plan    { competencies[{id,name,description,weight}], rubric, seedQuestions[] }
//   Session { id, createdAt, updatedAt, config, plan, turns[], status, report? }

import { uid, clamp } from './util.js';

export const LEVELS = ['Intern', 'New Grad', 'Junior', 'Mid', 'Senior', 'Staff', 'Lead'];
export const STYLES = [
  { id: 'behavioral', name: 'Behavioral', hint: 'STAR stories, ownership, collaboration.' },
  { id: 'technical', name: 'Technical', hint: 'Depth of craft, correctness, trade-offs.' },
  { id: 'system-design', name: 'System Design', hint: 'Architecture, scale, constraints.' },
  { id: 'case', name: 'Case / Product', hint: 'Structured problem-solving, metrics.' },
  { id: 'mixed', name: 'Mixed', hint: 'A balanced blend across question types.' },
];
export const DIFFICULTIES = ['easy', 'medium', 'hard'];

const HISTORY_KEY = 'interviewsim.history.v1';
const SESSION_PREFIX = 'interviewsim.session.';
const PROGRESS_KEY = 'interviewsim.progress.v1';

// --------------------------------------------------------------------------- //
//  Construction / normalization                                               //
// --------------------------------------------------------------------------- //
export function createConfig(partial = {}) {
  const focus = Array.isArray(partial.focus)
    ? partial.focus
    : String(partial.focus || '').split(',').map((s) => s.trim());
  const cfg = {
    role: String(partial.role || '').trim(),
    level: partial.level || 'Mid',
    style: partial.style || 'mixed',
    focus: focus.filter(Boolean).slice(0, 6),
    difficulty: DIFFICULTIES.includes(partial.difficulty) ? partial.difficulty : 'medium',
    maxQuestions: clamp(parseInt(partial.maxQuestions, 10) || 6, 3, 12),
    providerId: partial.providerId || 'mock',
  };
  return cfg;
}

export function createSession(config) {
  const now = Date.now();
  return {
    id: uid('sess'),
    createdAt: now,
    updatedAt: now,
    config: createConfig(config),
    plan: null,
    turns: [],
    status: 'designing', // designing | interviewing | complete
    report: null,
    difficulty: config && config.difficulty ? config.difficulty : 'medium',
  };
}

export function touch(session) {
  session.updatedAt = Date.now();
  return session;
}

export function addTurn(session, turn) {
  const t = Object.assign({ id: uid('t'), ts: Date.now() }, turn);
  session.turns.push(t);
  touch(session);
  return t;
}

// --------------------------------------------------------------------------- //
//  Derivations (used by the adaptive policy + the live meter)                 //
// --------------------------------------------------------------------------- //
export function competencies(session) {
  return (session.plan && session.plan.competencies) || [];
}

export function competencyById(session, id) {
  return competencies(session).find((c) => c.id === id) || null;
}

export function candidateTurns(session) {
  return session.turns.filter((t) => t.who === 'candidate');
}

export function interviewerTurns(session) {
  return session.turns.filter((t) => t.who === 'interviewer');
}

export function askedCount(session) {
  return interviewerTurns(session).length;
}

export function answeredCount(session) {
  return candidateTurns(session).filter((t) => t.eval).length;
}

// competencyId -> number of scored candidate answers touching it.
export function coverageMap(session) {
  const cov = {};
  for (const c of competencies(session)) cov[c.id] = 0;
  for (const t of candidateTurns(session)) {
    if (!t.eval) continue;
    const ids = new Set();
    if (t.competencyId) ids.add(t.competencyId);
    for (const s of (t.eval.scores || [])) if (s.competencyId) ids.add(s.competencyId);
    for (const id of ids) if (id in cov) cov[id] += 1;
  }
  return cov;
}

export function lastCandidateTurn(session) {
  const cand = candidateTurns(session);
  return cand.length ? cand[cand.length - 1] : null;
}

export function lastInterviewerTurn(session) {
  const iv = interviewerTurns(session);
  return iv.length ? iv[iv.length - 1] : null;
}

export function lastEval(session) {
  const t = lastCandidateTurn(session);
  return t && t.eval ? t.eval : null;
}

// --------------------------------------------------------------------------- //
//  Persistence (localStorage only — nothing leaves the browser)               //
// --------------------------------------------------------------------------- //
function safeParse(s, fallback) { try { return JSON.parse(s); } catch (_e) { return fallback; } }

export class HistoryStore {
  available() {
    try { const k = '__sim_test__'; localStorage.setItem(k, '1'); localStorage.removeItem(k); return true; }
    catch (_e) { return false; }
  }

  list() {
    const arr = safeParse(localStorage.getItem(HISTORY_KEY), []);
    return Array.isArray(arr) ? arr.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)) : [];
  }

  save(session) {
    if (!session || !session.id) return;
    try { localStorage.setItem(SESSION_PREFIX + session.id, JSON.stringify(session)); }
    catch (e) { console.warn('history save failed', e); return; }
    const entries = this.list().filter((e) => e.id !== session.id);
    entries.unshift({
      id: session.id,
      role: (session.config && session.config.role) || '(untitled)',
      level: (session.config && session.config.level) || '',
      status: session.status,
      providerId: (session.config && session.config.providerId) || '',
      updatedAt: session.updatedAt || Date.now(),
      questions: askedCount(session),
    });
    localStorage.setItem(HISTORY_KEY, JSON.stringify(entries.slice(0, 50)));
  }

  load(id) { return safeParse(localStorage.getItem(SESSION_PREFIX + id), null); }

  remove(id) {
    localStorage.removeItem(SESSION_PREFIX + id);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(this.list().filter((e) => e.id !== id)));
  }
}

// Autosave the in-progress session so a refresh never loses it.
export class ProgressStore {
  save(session) {
    try { localStorage.setItem(PROGRESS_KEY, JSON.stringify({ at: Date.now(), session })); }
    catch (_e) { /* quota — ignore */ }
  }
  load() { return safeParse(localStorage.getItem(PROGRESS_KEY), null); }
  clear() { try { localStorage.removeItem(PROGRESS_KEY); } catch (_e) { /* ignore */ } }
}
