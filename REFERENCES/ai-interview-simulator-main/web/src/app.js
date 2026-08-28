// app.js — UI orchestration. Wires the five subsystems around the shared
// Session: provider settings + key safety, interview config, the adaptive
// chat loop (ask → answer → evaluate → decide), the live competency meter,
// every UI state (hero / designing / thinking / errors / report), export,
// history, cancel/restart, and refresh-resilient autosave.

import { PRESETS, getPreset, createClient, UsageMeter, ERROR_COPY } from './providers.js';
import {
  LEVELS, STYLES, createConfig, createSession, addTurn, touch,
  competencies, competencyById, askedCount, answeredCount, lastInterviewerTurn,
  lastCandidateTurn, HistoryStore, ProgressStore,
} from './session.js';
import { makePlan } from './designer.js';
import { decideNextMove, generateQuestion } from './interviewer.js';
import { evaluateAnswer, aggregateCompetencies } from './evaluator.js';
import { generateReport, exportMarkdown, exportJson, download, reportFilename, bulletsHtml } from './report.js';
import { renderRadar } from './radar.js';
import { escapeHtml, mdInline, clamp } from './util.js';

const $ = (id) => document.getElementById(id);
const KEY_STORE_PREFIX = 'interviewsim.key.';
const PROVIDER_STORE = 'interviewsim.provider';

// Crafted inline marks (replace emoji for an editorial, on-brand feel).
// MARK_IV = the assessor "aperture/crosshair" (ties to the radar). MARK_YOU = candidate.
const MARK_IV = '<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.7"/><circle cx="12" cy="12" r="3.1" fill="currentColor"/><path d="M12 1.6V4.5M12 19.5v2.9M1.6 12H4.5M19.5 12h2.9" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';
const MARK_YOU = '<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="8.4" r="3.7" fill="currentColor"/><path d="M5 19.6c0-3.7 3.1-6.2 7-6.2s7 2.5 7 6.2" fill="currentColor"/></svg>';

const INTERVIEW_PRESETS = [
  { label: 'SWE — New Grad', file: 'samples/preset-swe-newgrad.json' },
  { label: 'PM — Mid', file: 'samples/preset-pm-mid.json' },
  { label: 'Data Analyst — Intern', file: 'samples/preset-data-analyst-intern.json' },
];

const state = {
  session: null,
  busy: false,
  abort: null,
  awaitingAnswer: false,
  usage: new UsageMeter(),
  history: new HistoryStore(),
  progress: new ProgressStore(),
};

// =========================================================================== //
//  Provider panel (BYOK) — mirrors product-031                                //
// =========================================================================== //
function initProviderPanel() {
  const sel = $('providerSelect');
  sel.innerHTML = '';
  for (const p of PRESETS) {
    const opt = document.createElement('option');
    opt.value = p.id; opt.textContent = p.name;
    sel.appendChild(opt);
  }
  const savedId = localStorage.getItem(PROVIDER_STORE) || 'mock';
  sel.value = getPreset(savedId) ? savedId : 'mock';
  sel.addEventListener('change', () => applyPreset(sel.value, true));
  $('toggleKey').addEventListener('click', () => {
    const k = $('keyInput');
    k.type = k.type === 'password' ? 'text' : 'password';
    $('toggleKey').textContent = k.type === 'password' ? 'Show' : 'Hide';
  });
  $('clearKey').addEventListener('click', () => {
    $('keyInput').value = '';
    localStorage.removeItem(KEY_STORE_PREFIX + $('providerSelect').value);
    setKeyStatus('Key cleared.', 'muted');
  });
  $('testKeyBtn').addEventListener('click', onTestKey);
  $('rememberKey').addEventListener('change', persistKeyMaybe);
  $('keyInput').addEventListener('change', persistKeyMaybe);
  applyPreset(sel.value, false);
}

function applyPreset(id, userInitiated) {
  const p = getPreset(id) || PRESETS[0];
  localStorage.setItem(PROVIDER_STORE, id);
  $('baseUrlInput').value = p.baseUrl || '';
  $('modelInput').value = p.model || '';
  const dl = $('modelList'); dl.innerHTML = '';
  for (const m of (p.models || [])) { const o = document.createElement('option'); o.value = m; dl.appendChild(o); }
  $('providerNote').textContent = p.note || '';
  const isMock = !!p.mock;
  $('keyInput').placeholder = isMock ? 'No key needed for the offline demo' : 'sk-…';
  $('keyInput').disabled = isMock;
  $('keyRow').classList.toggle('dim', isMock);
  if (p.keysUrl) {
    $('getKeyLink').href = p.keysUrl; $('getKeyLink').style.display = '';
    $('getKeyLink').textContent = 'Get a key ↗';
  } else { $('getKeyLink').style.display = 'none'; }
  const remembered = localStorage.getItem(KEY_STORE_PREFIX + id);
  $('keyInput').value = remembered || '';
  $('rememberKey').checked = !!remembered;
  if (userInitiated) setKeyStatus('', 'muted');
  updateProviderBadge();
}

function persistKeyMaybe() {
  const id = $('providerSelect').value;
  if ($('rememberKey').checked && $('keyInput').value) {
    localStorage.setItem(KEY_STORE_PREFIX + id, $('keyInput').value);
  } else {
    localStorage.removeItem(KEY_STORE_PREFIX + id);
  }
}

function providerConfig() {
  const id = $('providerSelect').value;
  const p = getPreset(id);
  if (p && p.mock) return { id, baseUrl: 'mock://demo', apiKey: 'mock', model: 'mock-model' };
  return { id, baseUrl: $('baseUrlInput').value.trim(), apiKey: $('keyInput').value, model: $('modelInput').value.trim() };
}

function setKeyStatus(msg, kind = 'muted') {
  const el = $('keyStatus'); el.textContent = msg; el.className = 'status ' + kind;
}

function updateProviderBadge() {
  const p = getPreset($('providerSelect').value);
  $('providerBadge').textContent = p ? p.name.replace(/\s*\(.*\)/, '') : '';
}

async function onTestKey() {
  const cfg = providerConfig();
  const p = getPreset(cfg.id);
  if (!p || !p.mock) {
    if (!cfg.baseUrl) return setKeyStatus('Enter a base URL.', 'err');
    if (!cfg.apiKey) return setKeyStatus('Enter an API key.', 'err');
    if (!cfg.model) return setKeyStatus('Enter a model name.', 'err');
  }
  persistKeyMaybe();
  setKeyStatus('Testing…', 'muted');
  $('testKeyBtn').disabled = true;
  try {
    const res = await createClient(cfg).validateKey();
    setKeyStatus(res.message || 'Key OK ✓', 'ok');
  } catch (err) {
    setKeyStatus(friendlyError(err), 'err');
  } finally { $('testKeyBtn').disabled = false; }
}

// =========================================================================== //
//  Setup panel                                                                //
// =========================================================================== //
function initSetupPanel() {
  const lvl = $('levelSelect');
  for (const l of LEVELS) { const o = document.createElement('option'); o.value = l; o.textContent = l; lvl.appendChild(o); }
  lvl.value = 'New Grad';
  const sty = $('styleSelect');
  for (const s of STYLES) { const o = document.createElement('option'); o.value = s.id; o.textContent = s.name; sty.appendChild(o); }
  sty.value = 'mixed';
  const updateHint = () => {
    const s = STYLES.find((x) => x.id === sty.value);
    $('styleHint').textContent = s ? s.hint : '';
  };
  sty.addEventListener('change', updateHint); updateHint();

  const wrap = $('presetButtons');
  for (const pr of INTERVIEW_PRESETS) {
    const b = document.createElement('button');
    b.className = 'chip'; b.textContent = pr.label;
    b.addEventListener('click', () => loadInterviewPreset(pr.file));
    wrap.appendChild(b);
  }
  $('sampleReportBtn').addEventListener('click', loadSampleReport);
  $('startBtn').addEventListener('click', onStart);
  $('roleInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') onStart(); });
}

function readConfig() {
  const diff = (document.querySelector('input[name="difficulty"]:checked') || {}).value || 'medium';
  return createConfig({
    role: $('roleInput').value,
    level: $('levelSelect').value,
    style: $('styleSelect').value,
    focus: $('focusInput').value,
    difficulty: diff,
    maxQuestions: $('maxQuestions').value,
    providerId: $('providerSelect').value,
  });
}

function applyConfigToForm(cfg) {
  $('roleInput').value = cfg.role || '';
  if (cfg.level) $('levelSelect').value = cfg.level;
  if (cfg.style) $('styleSelect').value = cfg.style;
  $('styleSelect').dispatchEvent(new Event('change'));
  $('focusInput').value = (cfg.focus || []).join(', ');
  const r = document.querySelector(`input[name="difficulty"][value="${cfg.difficulty || 'medium'}"]`);
  if (r) r.checked = true;
  if (cfg.maxQuestions) $('maxQuestions').value = String(clamp(cfg.maxQuestions, 4, 10));
}

async function loadInterviewPreset(file) {
  try {
    const resp = await fetch(file);
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    const cfg = await resp.json();
    applyConfigToForm(createConfig(cfg));
    toast('Preset loaded — press Start interview.');
  } catch (err) { toast('Could not load preset: ' + (err.message || err), false, true); }
}

async function loadSampleReport() {
  try {
    showOverlayLoading('Loading sample report…');
    const resp = await fetch('samples/completed-session-swe.json');
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    const sess = await resp.json();
    state.session = sess;
    applyConfigToForm(sess.config);
    hideOverlay();
    mountReport(sess);
    toast('Sample report loaded (offline demo).');
  } catch (err) { showOverlayError('Could not load the sample report: ' + (err.message || err), null); }
}

// =========================================================================== //
//  Interview lifecycle                                                        //
// =========================================================================== //
function ensureClientOrWarn() {
  const cfg = providerConfig();
  const p = getPreset(cfg.id);
  if (!(p && p.mock)) {
    if (!cfg.baseUrl || !cfg.model) { setKeyStatus('Set base URL + model (or pick the Demo provider).', 'err'); return null; }
    if (!cfg.apiKey) { setKeyStatus('Enter your API key (or pick the Demo provider).', 'err'); return null; }
  }
  persistKeyMaybe();
  return createClient(cfg);
}

async function onStart() {
  if (state.busy) return;
  const config = readConfig();
  if (!config.role) { toast('Enter a role or title first.', false, true); $('roleInput').focus(); return; }
  const client = ensureClientOrWarn();
  if (!client) return;

  state.usage.reset(); updateUsage();
  state.session = createSession(config);
  state.session.status = 'designing';
  showStage('interview');
  $('ivRoleTitle').textContent = `${config.role} · ${config.level}`;
  $('chatLog').innerHTML = '';
  renderMeter();
  setBusy(true);
  const abort = new AbortController(); state.abort = abort;
  showOverlayLoading(`Designing a ${config.style} interview for a ${config.level} ${config.role}…`);

  try {
    const plan = await makePlan(config, client.chat, {
      signal: abort.signal, onUsage: (u) => { state.usage.add(u); updateUsage(); },
    });
    state.session.plan = plan;
    state.session.status = 'interviewing';
    state.session.difficulty = config.difficulty;
    hideOverlay();
    renderPlanIntro(plan);
    renderMeter();
    autosave();
    await askNext(client);
  } catch (err) {
    if (isAbort(err)) { resetToHero(); }
    else { showOverlayError(friendlyError(err), () => onStart()); }
  } finally { setBusy(false); state.abort = null; }
}

async function askNext(client) {
  const move = decideNextMove(state.session);
  if (move.mode === 'wrapup') { await finishInterview(client); return; }

  state.session.difficulty = move.difficulty || state.session.difficulty;
  setBusy(true);
  state.awaitingAnswer = false;
  setComposerEnabled(false);
  const thinking = addThinking('Interviewer is thinking…');
  const abort = new AbortController(); state.abort = abort;
  try {
    const q = await generateQuestion(state.session, move, client.chat, {
      signal: abort.signal, onUsage: (u) => { state.usage.add(u); updateUsage(); },
    });
    removeThinking(thinking);
    const turn = addTurn(state.session, {
      who: 'interviewer', text: q.question, rationale: q.rationale,
      mode: move.mode, competencyId: move.competencyId, difficulty: move.difficulty,
    });
    appendInterviewer(turn, move);
    state.awaitingAnswer = true;
    setComposerEnabled(true);
    $('answerInput').focus();
    updateProgress();
    autosave();
  } catch (err) {
    removeThinking(thinking);
    if (isAbort(err)) { toast('Stopped.'); }
    else { showOverlayError(friendlyError(err), () => askNext(client)); }
  } finally { setBusy(false); state.abort = null; }
}

async function onSendAnswer() {
  if (state.busy || !state.awaitingAnswer || !state.session) return;
  const text = $('answerInput').value.trim();
  if (!text) { $('answerInput').focus(); return; }
  const ivTurn = lastInterviewerTurn(state.session);
  const compId = ivTurn ? ivTurn.competencyId : null;
  const comp = compId ? competencyById(state.session, compId) : null;

  const turn = addTurn(state.session, { who: 'candidate', text, competencyId: compId });
  appendCandidate(turn);
  $('answerInput').value = '';
  state.awaitingAnswer = false;
  setComposerEnabled(false);
  autosave();

  const client = ensureClientOrWarn();
  if (!client) { setComposerEnabled(true); state.awaitingAnswer = true; return; }

  setBusy(true);
  const thinking = addThinking('Evaluating your answer…');
  const abort = new AbortController(); state.abort = abort;
  try {
    const ev = await evaluateAnswer(state.session, {
      question: ivTurn ? ivTurn.text : '', answer: text,
      primaryId: compId, primaryName: comp ? comp.name : '', secondaryName: 'Communication',
    }, client.chat, { signal: abort.signal, onUsage: (u) => { state.usage.add(u); updateUsage(); } });
    removeThinking(thinking);
    turn.eval = ev; touch(state.session);
    attachEval(turn);
    renderMeter();
    autosave();
    await askNext(client);
  } catch (err) {
    removeThinking(thinking);
    if (isAbort(err)) { state.awaitingAnswer = true; setComposerEnabled(true); toast('Stopped.'); }
    else { showOverlayError(friendlyError(err), null); state.awaitingAnswer = true; setComposerEnabled(true); }
  } finally { setBusy(false); state.abort = null; }
}

async function onEndEarly() {
  if (!state.session || state.busy) return;
  if (answeredCount(state.session) === 0) { toast('Answer at least one question first.', false, true); return; }
  const client = ensureClientOrWarn();
  if (!client) return;
  await finishInterview(client);
}

async function finishInterview(client) {
  setBusy(true);
  state.awaitingAnswer = false;
  setComposerEnabled(false);
  showOverlayLoading('Compiling your competency report…');
  const abort = new AbortController(); state.abort = abort;
  try {
    await generateReport(state.session, client.chat, {
      signal: abort.signal, onUsage: (u) => { state.usage.add(u); updateUsage(); },
    });
    hideOverlay();
    mountReport(state.session);
    state.history.save(state.session);
    autosave();
  } catch (err) {
    if (isAbort(err)) { hideOverlay(); }
    else { showOverlayError(friendlyError(err), () => finishInterview(client)); }
  } finally { setBusy(false); state.abort = null; }
}

// =========================================================================== //
//  Chat rendering                                                             //
// =========================================================================== //
function renderPlanIntro(plan) {
  const chips = plan.competencies.map((c) => `<span class="comp-chip">${escapeHtml(c.name)}</span>`).join('');
  const node = elFromHtml(`<div class="chat-system">
    <div class="sys-mark">${MARK_IV}</div>
    <div><strong>Interview designed.</strong> Probing ${plan.competencies.length} competencies
      at <em>${escapeHtml(state.session.config.difficulty)}</em> difficulty:
      <div class="comp-chips">${chips}</div></div>
  </div>`);
  $('chatLog').appendChild(node); scrollChat();
}

function appendInterviewer(turn, move) {
  const comp = competencyById(state.session, turn.competencyId);
  const meta = [comp ? comp.name : '', turn.difficulty].filter(Boolean).join(' · ');
  const tag = move && move.mode === 'followup' ? '<span class="bubble-tag followup">follow-up</span>'
    : (move && move.mode === 'opening' ? '<span class="bubble-tag">opening</span>' : '');
  const node = elFromHtml(`<div class="msg interviewer">
    <div class="avatar">${MARK_IV}</div>
    <div class="bubble">
      <div class="bubble-meta">${escapeHtml(meta)} ${tag}</div>
      <div class="bubble-text">${escapeHtml(turn.text)}</div>
      ${turn.rationale ? `<details class="bubble-why"><summary>why this question</summary>${escapeHtml(turn.rationale)}</details>` : ''}
    </div>
  </div>`);
  $('chatLog').appendChild(node); scrollChat();
}

function appendCandidate(turn) {
  const node = elFromHtml(`<div class="msg candidate" data-turn="${turn.id}">
    <div class="bubble">
      <div class="bubble-text">${escapeHtml(turn.text)}</div>
      <div class="eval-slot"></div>
    </div>
    <div class="avatar you">${MARK_YOU}</div>
  </div>`);
  $('chatLog').appendChild(node); scrollChat();
}

function attachEval(turn) {
  const row = document.querySelector(`.msg.candidate[data-turn="${turn.id}"] .eval-slot`);
  if (!row || !turn.eval) return;
  const ev = turn.eval;
  const scale = (state.session.plan && state.session.plan.rubric && state.session.plan.rubric.scale) || 5;
  const scores = (ev.scores || []).map((s) =>
    `<span class="score-pill ${band(s.score, scale)}">${escapeHtml(s.competency)} ${s.score}/${scale}</span>`).join('');
  row.innerHTML = `<div class="eval-chip ${ev.signal}">
    <span class="signal-dot"></span><span class="signal-word">${ev.signal}</span>
    <span class="score-pills">${scores}</span>
  </div>${ev.gap ? `<div class="eval-gap">↗ ${escapeHtml(ev.gap)}</div>` : ''}`;
  scrollChat();
}

function addThinking(label) {
  const node = elFromHtml(`<div class="msg interviewer thinking-msg">
    <div class="avatar">${MARK_IV}</div>
    <div class="bubble"><div class="dots"><span></span><span></span><span></span></div>
      <span class="thinking-label">${escapeHtml(label)}</span></div>
  </div>`);
  $('chatLog').appendChild(node); scrollChat();
  return node;
}
function removeThinking(node) { if (node && node.parentNode) node.parentNode.removeChild(node); }

function renderChat() {
  const log = $('chatLog'); log.innerHTML = '';
  if (state.session.plan) renderPlanIntro(state.session.plan);
  for (const t of state.session.turns) {
    if (t.who === 'interviewer') appendInterviewer(t, { mode: t.mode });
    else { appendCandidate(t); if (t.eval) attachEval(t); }
  }
}

function setComposerEnabled(on) {
  $('answerInput').disabled = !on;
  $('sendBtn').disabled = !on;
  $('composer').classList.toggle('disabled', !on);
}

function updateProgress() {
  const s = state.session;
  if (!s) return;
  const max = s.config.maxQuestions;
  $('ivProgress').textContent = `Question ${askedCount(s)} of ~${max}`;
}

function scrollChat() { const l = $('chatLog'); l.scrollTop = l.scrollHeight; }

// =========================================================================== //
//  Live competency meter                                                      //
// =========================================================================== //
function renderMeter() {
  const s = state.session; if (!s) return;
  const agg = aggregateCompetencies(s);
  $('meterOverall').textContent = agg.overall != null ? `${agg.overall}/${agg.scale}` : '';
  const bars = competencies(s).map((c) => {
    const p = agg.perComp.find((x) => x.id === c.id) || { score: null, count: 0 };
    const pct = p.score != null ? (p.score / agg.scale) * 100 : 0;
    const val = p.score != null ? `${p.score}` : '—';
    return `<div class="meter-row">
      <div class="meter-label" title="${escapeHtml(c.name)}">${escapeHtml(c.name)}</div>
      <div class="meter-track"><div class="meter-fill ${band(p.score, agg.scale)}" style="width:${pct}%"></div></div>
      <div class="meter-val">${val}<span class="muted tiny"> ·${p.count}</span></div>
    </div>`;
  }).join('');
  $('meterBars').innerHTML = bars || '<p class="muted tiny">No competencies yet.</p>';
}

// =========================================================================== //
//  Report dashboard                                                           //
// =========================================================================== //
function mountReport(session) {
  state.session = session;
  state.awaitingAnswer = false;
  showStage('report');
  const rep = session.report || {};
  const scale = rep.scale || 5;
  $('repRoleTitle').textContent = `${session.config.role || 'Candidate'} · ${session.config.level}`;
  $('repVerdict').textContent = rep.verdict || '—';
  $('repVerdict').className = 'verdict-badge ' + verdictBand(rep.overall, scale);
  $('repOverall').textContent = rep.overall != null ? rep.overall : '–';
  $('repScale').textContent = rep.overall != null ? `/ ${scale}` : '';
  $('repSummary').textContent = rep.summary || '';
  drawRing(rep.overall, scale);

  const radarData = (rep.radar && rep.radar.length) ? rep.radar : aggregateCompetencies(session).perComp;
  renderRadar($('radarBox'), radarData.map((p) => ({ name: p.name, score: p.score })), { scale });

  renderBreakdown(radarData, scale);
  $('strengthsList').innerHTML = bulletsHtml(rep.strengths || []);
  $('improvementsList').innerHTML = bulletsHtml(rep.improvements || []);
  renderModelAnswers(rep.modelAnswers || []);
  renderReportTranscript(session, scale);

  $('exportMdBtn').onclick = () => download(reportFilename(session, 'md'), exportMarkdown(session), 'text/markdown');
  $('exportJsonBtn').onclick = () => download(reportFilename(session, 'json'), exportJson(session), 'application/json');
}

function renderBreakdown(perComp, scale) {
  const html = perComp.map((p) => {
    const pct = p.score != null ? (p.score / scale) * 100 : 0;
    return `<div class="bd-row">
      <div class="bd-top"><span class="bd-name">${escapeHtml(p.name)}</span>
        <span class="bd-score ${band(p.score, scale)}">${p.score == null ? '—' : `${p.score}/${scale}`}</span></div>
      <div class="bd-track"><div class="bd-fill ${band(p.score, scale)}" style="width:${pct}%"></div></div>
      <div class="bd-meta muted tiny">${p.count} answer${p.count === 1 ? '' : 's'} scored</div>
    </div>`;
  }).join('');
  $('breakdownList').innerHTML = html || '<p class="muted small">No competencies scored.</p>';
}

function renderModelAnswers(list) {
  if (!list.length) { $('modelAnswers').innerHTML = '<p class="muted small">No model answers available.</p>'; return; }
  $('modelAnswers').innerHTML = list.map((m, i) => `<details class="model-item"${i === 0 ? ' open' : ''}>
    <summary>${escapeHtml(m.competency)}</summary>
    <p>${mdInline(m.answer || '')}</p>
  </details>`).join('');
}

function renderReportTranscript(session, scale) {
  const turns = session.turns; let qn = 0; const out = [];
  for (const t of turns) {
    if (t.who === 'interviewer') {
      qn += 1;
      const comp = competencyById(session, t.competencyId);
      out.push(`<div class="tr-q"><span class="tr-qn">Q${qn}</span>
        <span class="tr-meta muted tiny">${escapeHtml([comp ? comp.name : '', t.difficulty, t.mode].filter(Boolean).join(' · '))}</span>
        <div>${escapeHtml(t.text)}</div></div>`);
    } else {
      out.push(`<div class="tr-a"><div class="tr-atext">${escapeHtml(t.text || '(no answer)')}</div>`);
      if (t.eval) {
        const sc = (t.eval.scores || []).map((s) => `${escapeHtml(s.competency)} ${s.score}/${scale}`).join(' · ');
        out.push(`<div class="tr-eval ${t.eval.signal}">${t.eval.signal} — ${sc}${t.eval.gap ? ` · ${escapeHtml(t.eval.gap)}` : ''}</div>`);
      }
      out.push('</div>');
    }
  }
  $('repTranscript').innerHTML = out.join('');
}

function drawRing(overall, scale) {
  const c = $('ringFg'); if (!c) return;
  const r = 42; const circ = 2 * Math.PI * r;
  const pct = overall != null ? clamp(overall / scale, 0, 1) : 0;
  c.style.strokeDasharray = `${circ}`;
  c.style.strokeDashoffset = `${circ * (1 - pct)}`;
  c.setAttribute('class', 'ring-fg ' + band(overall, scale));
}

// =========================================================================== //
//  Stages / overlay / states                                                  //
// =========================================================================== //
function showStage(name) {
  $('stageHero').style.display = name === 'hero' ? '' : 'none';
  $('stageInterview').style.display = name === 'interview' ? '' : 'none';
  $('stageReport').style.display = name === 'report' ? '' : 'none';
}

function showOverlayLoading(msg) {
  const o = $('overlay'); o.style.display = 'flex'; o.classList.remove('is-error');
  $('overlayBody').innerHTML = `<div class="loader" aria-hidden="true"><span class="loader-bar"></span></div>
    <p class="loader-label">${escapeHtml(msg)}</p>
    <button id="overlayCancel" class="btn ghost small">Cancel</button>`;
  $('overlayCancel').addEventListener('click', cancel);
}

function showOverlayError(msg, retryFn) {
  const o = $('overlay'); o.style.display = 'flex'; o.classList.add('is-error');
  $('overlayBody').innerHTML = `<div class="state-error">
      <div class="error-badge" aria-hidden="true">⚠️</div>
      <h3>That didn’t go through</h3>
      <p class="err-text">${escapeHtml(msg)}</p>
      <div class="row">
        ${retryFn ? '<button id="retryBtn" class="btn primary small">Retry</button>' : ''}
        <button id="dismissBtn" class="btn ghost small">Dismiss</button>
      </div></div>`;
  if (retryFn) $('retryBtn').addEventListener('click', () => { hideOverlay(); retryFn(); });
  $('dismissBtn').addEventListener('click', () => {
    hideOverlay();
    if (!state.session || !state.session.plan) resetToHero();
  });
}
function hideOverlay() { $('overlay').style.display = 'none'; }

function setBusy(b) {
  state.busy = b;
  $('startBtn').disabled = b;
  const cb = $('cancelBtn'); if (cb) cb.style.display = b ? '' : 'none';
}

function cancel() { if (state.abort) state.abort.abort(); }

function resetToHero() {
  state.session = null; state.awaitingAnswer = false;
  state.progress.clear();
  showStage('hero'); hideOverlay();
}

function onRestart() {
  if (state.busy) cancel();
  resetToHero();
  toast('Interview reset. Tweak the setup and start again.');
}

function onNew() { resetToHero(); }

// =========================================================================== //
//  History drawer                                                             //
// =========================================================================== //
function initToolbar() {
  $('historyBtn').addEventListener('click', () => { renderHistory(); $('historyDrawer').classList.toggle('open'); });
  $('closeHistory').addEventListener('click', () => $('historyDrawer').classList.remove('open'));
  $('cancelBtn').addEventListener('click', cancel);
  $('restartBtn').addEventListener('click', onRestart);
  $('endBtn').addEventListener('click', onEndEarly);
  $('newBtn').addEventListener('click', onNew);
  $('sendBtn').addEventListener('click', onSendAnswer);
  $('answerInput').addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); onSendAnswer(); }
  });
}

function renderHistory() {
  const list = $('historyList'); list.innerHTML = '';
  const items = state.history.list();
  if (!items.length) { list.innerHTML = '<p class="muted small">No past interviews yet.</p>'; return; }
  for (const it of items) {
    const row = document.createElement('div'); row.className = 'history-item';
    row.innerHTML = `<div><strong>${escapeHtml(it.role || '(untitled)')}</strong>
      <div class="muted small">${escapeHtml(it.level || '')} · ${it.status} · ${it.questions || 0} Q · ${new Date(it.updatedAt).toLocaleString()}</div></div>`;
    const open = document.createElement('button'); open.className = 'chip'; open.textContent = 'Open';
    open.addEventListener('click', () => {
      const sess = state.history.load(it.id);
      if (sess) { $('historyDrawer').classList.remove('open'); openSession(sess); }
    });
    const del = document.createElement('button'); del.className = 'chip danger'; del.textContent = '✕'; del.title = 'Delete';
    del.addEventListener('click', () => { state.history.remove(it.id); renderHistory(); });
    row.appendChild(open); row.appendChild(del); list.appendChild(row);
  }
}

function openSession(sess) {
  state.session = sess;
  applyConfigToForm(sess.config);
  if (sess.status === 'complete' && sess.report) { mountReport(sess); }
  else {
    showStage('interview');
    $('ivRoleTitle').textContent = `${sess.config.role} · ${sess.config.level}`;
    renderChat(); renderMeter(); updateProgress();
    const last = sess.turns[sess.turns.length - 1];
    state.awaitingAnswer = !!(last && last.who === 'interviewer');
    setComposerEnabled(state.awaitingAnswer);
    if (!state.awaitingAnswer) toast('Resumed. Press “End & score” or continue from the setup.');
  }
}

// =========================================================================== //
//  Misc helpers                                                               //
// =========================================================================== //
function band(score, scale = 5) {
  if (score == null) return 'none';
  const p = score / scale;
  if (p >= 0.78) return 'good';
  if (p >= 0.56) return 'ok';
  return 'low';
}
function verdictBand(overall, scale = 5) {
  if (overall == null) return 'none';
  const p = overall / scale;
  if (p >= 0.7) return 'good';
  if (p >= 0.55) return 'ok';
  return 'low';
}

function updateUsage() {
  const u = state.usage;
  $('usageMeter').textContent = u.calls ? `${u.total.toLocaleString()} tok · ${u.calls} call(s)` : '';
}

function autosave() { if (state.session) state.progress.save(state.session); }

function isAbort(err) { return err && (err.name === 'AbortError' || err.kind === 'aborted'); }
function friendlyError(err) {
  if (!err) return 'Unknown error.';
  if (err.kind && ERROR_COPY[err.kind]) {
    return ERROR_COPY[err.kind] + (err.detail ? ` (${String(err.detail).slice(0, 140)})` : '');
  }
  return err.message || String(err);
}

function elFromHtml(html) {
  const tpl = document.createElement('template'); tpl.innerHTML = html.trim();
  return tpl.content.firstChild;
}

let toastTimer = null;
function toast(msg, sticky = false, isError = false) {
  const t = $('toast'); t.textContent = msg; t.className = 'toast show' + (isError ? ' error' : '');
  if (toastTimer) clearTimeout(toastTimer);
  if (!sticky) toastTimer = setTimeout(() => { t.className = 'toast'; }, 3400);
}

// =========================================================================== //
//  Resume + boot                                                              //
// =========================================================================== //
function maybeOfferResume() {
  const saved = state.progress.load();
  if (saved && saved.session && saved.session.config) {
    const s = saved.session;
    const banner = $('resumeBanner'); banner.style.display = 'flex';
    const label = s.status === 'complete' ? 'report' : `${askedCount(s)} question(s)`;
    $('resumeText').textContent = `Resume “${s.config.role || 'last interview'}” (${label})?`;
    $('resumeYes').onclick = () => { banner.style.display = 'none'; openSession(s); };
    $('resumeNo').onclick = () => { state.progress.clear(); banner.style.display = 'none'; };
  }
}

function boot() {
  if (typeof location !== 'undefined' && location.search.includes('debug')) window.__sim = state;
  initProviderPanel();
  initSetupPanel();
  initToolbar();
  if (!state.history.available()) toast('localStorage unavailable — history/resume disabled.', false, true);
  showStage('hero');
  maybeOfferResume();
}

document.addEventListener('DOMContentLoaded', boot);
