// designer.js — Subsystem 1: Interview Designer.
//
// Turns a Config (role / level / style / focus / difficulty) into an interview
// PLAN: the competencies to probe, a 1-5 scoring rubric, and one seed question
// per competency. Uses constrained JSON generation with the same repair/retry
// discipline as the rest of the app, and ALWAYS degrades to a deterministic
// fallback plan so the interview can start even if the model misbehaves.

import { repairJson, slug, clamp } from './util.js';

const PLAN_SCHEMA = `Return ONLY a JSON object (no prose, no markdown fences) of exactly this shape:
{
  "competencies": [
    { "name": "short competency name", "description": "one sentence on what a great answer shows", "weight": 1 }
  ],
  "rubric": {
    "scale": 5,
    "levels": [ { "score": 1, "label": "Poor", "descriptor": "..." }, ... up to score 5 ],
    "note": "one sentence on how to score for this role/level"
  },
  "seedQuestions": [
    { "competency": "matching competency name", "text": "an opening question", "difficulty": "easy|medium|hard" }
  ]
}
Rules:
- Produce 4 to 6 competencies tailored to the role, level, and interview style.
- If focus areas are given, make sure they are represented as competencies.
- Exactly one seed question per competency; difficulty should match the requested baseline.
- Keep names short (2-4 words). Keep descriptions and questions to one sentence.`;

export function buildPlanMessages(config) {
  const focus = (config.focus && config.focus.length) ? config.focus.join(', ') : '(none specified)';
  const system = 'You are an expert interview designer who builds rigorous, fair, role-specific mock interviews. '
    + PLAN_SCHEMA;
  const user = `Action: plan
Design a mock interview.
Role: """${config.role || 'General role'}"""
Level: """${config.level}"""
Style: """${config.style}"""
Focus: """${focus}"""
Difficulty: """${config.difficulty}"""

Produce the competencies, rubric, and one seed question each.`;
  return [
    { role: 'system', content: system },
    { role: 'user', content: user },
  ];
}

// Deterministic, schema-valid plan used as the fallback (and a fast offline path).
export function fallbackPlan(config) {
  const base = [
    { name: 'Problem Solving', description: 'Breaks ambiguous problems into clear, well-reasoned steps.' },
    { name: 'Technical Depth', description: 'Shows correct, detailed command of the core craft for the role.' },
    { name: 'Communication', description: 'Explains thinking clearly with structure and concrete detail.' },
    { name: 'Domain Judgment', description: 'Applies practical prioritization and real-world constraints.' },
    { name: 'Collaboration & Ownership', description: 'Works well with others, handles feedback, drives outcomes.' },
  ];
  const comps = [];
  const seen = new Set();
  const add = (name, description) => {
    const id = slug(name);
    if (seen.has(id) || !name) return;
    seen.add(id);
    comps.push({ id, name, description, weight: 1 });
  };
  for (const f of (config.focus || []).slice(0, 3)) add(f, `Targeted focus area for this interview: ${f}.`);
  for (const b of base) { if (comps.length >= 5) break; add(b.name, b.description); }

  return normalizePlan({
    competencies: comps,
    rubric: defaultRubric(config),
    seedQuestions: comps.map((c) => ({
      competency: c.name,
      text: `To start, tell me about your experience with ${c.name.toLowerCase()} and a concrete example you're proud of.`,
      difficulty: config.difficulty,
    })),
    summary: `A ${config.style} mock interview for a ${config.level} ${config.role || 'candidate'}, probing ${comps.length} competencies.`,
  }, config);
}

function defaultRubric(config) {
  return {
    scale: 5,
    levels: [
      { score: 1, label: 'Poor', descriptor: 'Inaccurate, vague, or off-topic with no supporting reasoning.' },
      { score: 2, label: 'Weak', descriptor: 'Partly relevant but shallow, with notable gaps or errors.' },
      { score: 3, label: 'Adequate', descriptor: 'Correct and reasonable; covers the basics with some structure.' },
      { score: 4, label: 'Strong', descriptor: 'Clear and well-structured with depth, trade-offs, and concrete detail.' },
      { score: 5, label: 'Exceptional', descriptor: 'Insightful and complete; anticipates edge cases and second-order effects.' },
    ],
    note: `Score each answer 1-5 for a ${config.level} candidate at ${config.difficulty} difficulty.`,
  };
}

// Coerce arbitrary model output into a clean, internally-consistent Plan.
export function normalizePlan(raw, config) {
  const comps = [];
  const seen = new Set();
  const rawComps = Array.isArray(raw && raw.competencies) ? raw.competencies : [];
  for (const c of rawComps) {
    if (!c) continue;
    const name = String(c.name || c.competency || c.label || '').trim();
    if (!name) continue;
    const id = slug(name);
    if (seen.has(id)) continue;
    seen.add(id);
    comps.push({
      id,
      name,
      description: String(c.description || c.desc || '').trim() || `What strong ${name} looks like.`,
      weight: clamp(Number(c.weight) || 1, 0.25, 4),
    });
  }
  // Guarantee a usable plan even if the model returned nothing usable.
  if (comps.length < 3) return fallbackPlan(config);

  const byName = new Map(comps.map((c) => [slug(c.name), c]));
  const seeds = [];
  const rawSeeds = Array.isArray(raw && raw.seedQuestions) ? raw.seedQuestions : [];
  for (const s of rawSeeds) {
    if (!s) continue;
    const cname = String(s.competency || s.name || '').trim();
    const comp = byName.get(slug(cname)) || null;
    const text = String(s.text || s.question || '').trim();
    if (!text) continue;
    seeds.push({
      competencyId: comp ? comp.id : (comps[seeds.length % comps.length].id),
      competency: comp ? comp.name : cname,
      text,
      difficulty: DIFF(s.difficulty, config.difficulty),
    });
  }
  // Ensure one seed per competency.
  for (const c of comps) {
    if (!seeds.some((s) => s.competencyId === c.id)) {
      seeds.push({
        competencyId: c.id,
        competency: c.name,
        text: `Tell me about your experience with ${c.name.toLowerCase()} and walk me through a concrete example.`,
        difficulty: config.difficulty,
      });
    }
  }

  const rubric = normalizeRubric(raw && raw.rubric, config);
  return {
    competencies: comps,
    rubric,
    seedQuestions: seeds,
    summary: String((raw && raw.summary) || '').trim()
      || `A ${config.style} mock interview for a ${config.level} ${config.role || 'candidate'}, probing ${comps.length} competencies.`,
  };
}

function DIFF(v, dflt) {
  const d = String(v || '').toLowerCase();
  return ['easy', 'medium', 'hard'].includes(d) ? d : dflt;
}

function normalizeRubric(raw, config) {
  if (!raw || !Array.isArray(raw.levels) || raw.levels.length < 2) return defaultRubric(config);
  const levels = raw.levels
    .map((l) => ({
      score: clamp(parseInt(l.score, 10) || 0, 1, 5),
      label: String(l.label || '').trim() || `Level ${l.score}`,
      descriptor: String(l.descriptor || l.description || '').trim(),
    }))
    .filter((l) => l.score)
    .sort((a, b) => a.score - b.score);
  return {
    scale: clamp(parseInt(raw.scale, 10) || 5, 3, 10),
    levels: levels.length >= 2 ? levels : defaultRubric(config).levels,
    note: String(raw.note || '').trim() || defaultRubric(config).note,
  };
}

// makePlan(config, chat, { signal, onUsage }) -> Plan
// `chat` is a bound provider chat fn: (messages, opts) => { content, usage }.
export async function makePlan(config, chat, { signal, onUsage } = {}) {
  const messages = buildPlanMessages(config);
  let content;
  try {
    const res = await chat(messages, { temperature: 0.5, maxTokens: 1400, signal, jsonMode: true });
    if (onUsage) onUsage(res.usage);
    content = res.content;
  } catch (err) {
    // Provider/auth/network errors propagate — the UI maps them to copy.
    if (err && (err.name === 'AbortError' || err.kind)) throw err;
    return fallbackPlan(config);
  }
  try {
    return normalizePlan(repairJson(content), config);
  } catch (_e) {
    // One repair pass, then fall back rather than blocking the interview.
    try {
      const retry = await chat(buildPlanMessages(config).concat([
        { role: 'assistant', content },
        { role: 'user', content: 'That was not valid JSON for the schema. Return ONLY the corrected JSON object.' },
      ]), { temperature: 0.1, maxTokens: 1400, signal, jsonMode: true });
      if (onUsage) onUsage(retry.usage);
      return normalizePlan(repairJson(retry.content), config);
    } catch (_e2) {
      return fallbackPlan(config);
    }
  }
}
