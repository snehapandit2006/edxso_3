// report.js — Subsystem 5: Feedback & Report.
//
// Aggregates the running competency estimates into the final report: the radar
// data, a narrative (summary + strengths + improvements + verdict), and a model
// answer per competency. Falls back to a synthesized report if the model call
// fails, so a complete report ALWAYS renders. Also owns Markdown/JSON export.

import { repairJson, slug, round1, escapeHtml } from './util.js';
import { competencies, candidateTurns, interviewerTurns, askedCount, answeredCount } from './session.js';
import { aggregateCompetencies } from './evaluator.js';

const REPORT_SCHEMA = `Return ONLY a JSON object (no prose, no fences):
{
  "summary": "2-3 sentence overall assessment",
  "verdict": "one short label, e.g. 'Lean hire' or 'More practice needed'",
  "strengths": ["3 concise, specific strengths"],
  "improvements": ["3 concise, specific, actionable improvements"],
  "modelAnswers": [ { "competency": "competency name", "answer": "a concise exemplary answer (2-4 sentences)" } ]
}`;

export function buildReportMessages(session, agg) {
  const cfg = session.config;
  const compNames = competencies(session).map((c) => c.name).join(', ');
  const scoreLines = agg.perComp
    .filter((p) => p.score != null)
    .map((p) => `${p.name}: ${p.score}`)
    .join('\n');
  const system = 'You are an interview coach writing a candid, constructive debrief. Be specific and kind; '
    + 'tie feedback to the scores. ' + REPORT_SCHEMA;
  const user = `Action: report
Role: """${cfg.role || 'General role'}"""
Level: """${cfg.level}"""
Competencies: """${compNames}"""
Scores:
"""${scoreLines || '(no scores)'}"""
Overall: """${agg.overall != null ? agg.overall + '/' + agg.scale : 'n/a'}"""

Write the debrief: summary, verdict, strengths, improvements, and one model answer per competency.`;
  return [
    { role: 'system', content: system },
    { role: 'user', content: user },
  ];
}

function asList(v, n) {
  const arr = Array.isArray(v) ? v : (v == null ? [] : [v]);
  return arr.map((s) => String(s || '').trim()).filter(Boolean).slice(0, n);
}

export function normalizeReport(raw, session, agg) {
  const byName = new Map(competencies(session).map((c) => [slug(c.name), c]));
  const modelAnswers = [];
  const seen = new Set();
  for (const m of (Array.isArray(raw && raw.modelAnswers) ? raw.modelAnswers : [])) {
    if (!m) continue;
    const name = String(m.competency || m.name || '').trim();
    const comp = byName.get(slug(name));
    const id = comp ? comp.id : slug(name);
    if (seen.has(id)) continue;
    seen.add(id);
    modelAnswers.push({
      competencyId: id,
      competency: comp ? comp.name : (name || 'General'),
      answer: String(m.answer || m.text || '').trim(),
    });
  }

  return {
    generatedAt: Date.now(),
    overall: agg.overall,
    scale: agg.scale,
    verdict: String((raw && raw.verdict) || '').trim() || verdictFor(agg.overall, agg.scale),
    summary: String((raw && raw.summary) || '').trim() || synthSummary(session, agg),
    strengths: asList(raw && raw.strengths, 5).length ? asList(raw.strengths, 5) : synthStrengths(agg),
    improvements: asList(raw && raw.improvements, 5).length ? asList(raw.improvements, 5) : synthImprovements(agg),
    modelAnswers,
    radar: agg.perComp,
  };
}

function verdictFor(overall, scale = 5) {
  if (overall == null) return 'Incomplete';
  const pct = overall / scale;
  if (pct >= 0.8) return 'Strong hire';
  if (pct >= 0.7) return 'Lean hire';
  if (pct >= 0.55) return 'Borderline';
  return 'More practice needed';
}

function ranked(agg) {
  return agg.perComp.filter((p) => p.score != null).slice().sort((a, b) => b.score - a.score);
}
function synthSummary(session, agg) {
  const r = ranked(agg);
  const role = session.config.role || 'the candidate';
  if (!r.length) return `Interview for ${role} did not collect enough answers to assess.`;
  return `Across ${r.length} competencies, ${role} averaged ${agg.overall}/${agg.scale}. `
    + `Strongest in ${r[0].name}; most room to grow in ${r[r.length - 1].name}.`;
}
function synthStrengths(agg) {
  const r = ranked(agg).slice(0, 2);
  const out = r.map((p) => `Strong **${p.name}** (${p.score}/${agg.scale}) — the clearest, most concrete answers.`);
  out.push('Held structure as the questions got harder.');
  return out;
}
function synthImprovements(agg) {
  const r = ranked(agg);
  const low = r.slice(-2).reverse();
  const out = low.map((p) => `Deepen **${p.name}** (${p.score}/${agg.scale}) — lead with structure, then concrete detail.`);
  out.push('State the headline answer first, then support it with examples and trade-offs.');
  return out;
}

// generateReport(session, chat, { signal, onUsage }) -> report (also stored on session.report)
export async function generateReport(session, chat, { signal, onUsage } = {}) {
  const agg = aggregateCompetencies(session);
  let report;
  try {
    const res = await chat(buildReportMessages(session, agg),
      { temperature: 0.5, maxTokens: 1400, signal, jsonMode: true });
    if (onUsage) onUsage(res.usage);
    report = normalizeReport(repairJson(res.content), session, agg);
  } catch (err) {
    if (err && err.name === 'AbortError') throw err;
    // Any provider/parse error → fully synthesized (offline-safe) report.
    report = normalizeReport({}, session, agg);
  }
  session.report = report;
  session.status = 'complete';
  return report;
}

// --------------------------------------------------------------------------- //
//  Export                                                                      //
// --------------------------------------------------------------------------- //
export function download(filename, content, mime = 'text/plain') {
  const blob = content instanceof Blob ? content : new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function reportFilename(session, ext) {
  const base = `${session.config.role || 'interview'}-${session.config.level || ''}`
    .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
  return `${base || 'mock-interview'}-report.${ext}`;
}

export function exportJson(session) {
  return JSON.stringify(session, null, 2);
}

export function exportMarkdown(session) {
  const cfg = session.config;
  const rep = session.report || normalizeReport({}, session, aggregateCompetencies(session));
  const L = [];
  L.push(`# Mock Interview Report — ${cfg.role || 'Candidate'} (${cfg.level})`);
  L.push('');
  L.push(`> ${cfg.style} interview · ${cfg.difficulty} difficulty · ${askedCount(session)} questions · `
    + `${answeredCount(session)} answered · provider: ${cfg.providerId}`);
  L.push('');
  L.push(`**Overall: ${rep.verdict}${rep.overall != null ? ` — ${rep.overall}/${rep.scale}` : ''}**`);
  L.push('');
  if (rep.summary) { L.push(rep.summary); L.push(''); }

  L.push('## Competency scores');
  L.push('');
  L.push('| Competency | Score | Times probed |');
  L.push('| --- | --- | --- |');
  for (const p of rep.radar) {
    L.push(`| ${p.name} | ${p.score == null ? '—' : `${p.score}/${rep.scale}`} | ${p.count} |`);
  }
  L.push('');

  L.push('## Strengths');
  L.push('');
  for (const s of rep.strengths) L.push(`- ${s}`);
  L.push('');
  L.push('## Areas to improve');
  L.push('');
  for (const s of rep.improvements) L.push(`- ${s}`);
  L.push('');

  if (rep.modelAnswers.length) {
    L.push('## Model answers');
    L.push('');
    for (const m of rep.modelAnswers) {
      L.push(`### ${m.competency}`);
      L.push('');
      L.push(m.answer || '_(none)_');
      L.push('');
    }
  }

  L.push('## Transcript');
  L.push('');
  const turns = session.turns;
  let qn = 0;
  for (let i = 0; i < turns.length; i += 1) {
    const t = turns[i];
    if (t.who === 'interviewer') {
      qn += 1;
      const tag = [t.competencyId, t.difficulty].filter(Boolean).join(', ');
      L.push(`**Q${qn}${tag ? ` (${tag})` : ''}:** ${t.text}`);
    } else {
      L.push('');
      L.push(`**A:** ${t.text || '_(no answer)_'}`);
      if (t.eval) {
        const sc = (t.eval.scores || []).map((s) => `${s.competency} ${s.score}/${rep.scale}`).join('; ');
        L.push('');
        L.push(`_Evaluation (${t.eval.signal}): ${sc}${t.eval.gap ? ` — ${t.eval.gap}` : ''}_`);
      }
      L.push('');
    }
  }
  L.push('');
  L.push('_Generated by AI Interview Simulator (BYOK). Key never stored or logged._');
  L.push('');
  return L.join('\n');
}

// Tiny HTML helper for the in-app report list rendering (used by app.js).
export function bulletsHtml(arr) {
  return (arr || []).map((s) => `<li>${escapeHtml(s).replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')}</li>`).join('');
}

export { round1 };
