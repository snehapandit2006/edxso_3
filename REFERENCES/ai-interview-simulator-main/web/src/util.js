// util.js — shared, dependency-free helpers used across every subsystem.
//
// Pure functions only (no DOM, no provider calls), so they are trivially unit
// testable. The JSON-repair routines are reused from product-031 (proven on
// real provider output); the Python test-suite ports the same decision rules
// (see tests/interview_logic.py) to keep JS and tests in lock-step.

let _counter = 0;
export function uid(prefix = 'id') {
  _counter += 1;
  return `${prefix}_${Date.now().toString(36)}_${_counter.toString(36)}`;
}

export function clamp(n, lo, hi) {
  return Math.max(lo, Math.min(hi, n));
}

export function round1(n) {
  return Math.round((Number(n) || 0) * 10) / 10;
}

export function slug(text) {
  const s = String(text || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return s || 'item';
}

export function escapeHtml(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// Render a tiny, safe subset of Markdown (**bold**, *italic*, `code`) to HTML.
// Input is escaped first, so this never injects markup.
export function mdInline(s) {
  return escapeHtml(s)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*])\*([^*]+)\*/g, '$1<em>$2</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
}

// ---------------------------------------------------------------------------
//  JSON extraction + repair (tolerant parsing of model output)
// ---------------------------------------------------------------------------

// Strip ```json ... ``` / ``` ... ``` fences.
export function stripFences(text) {
  if (!text) return '';
  const t = String(text).trim();
  const fence = t.match(/```(?:json|JSON)?\s*([\s\S]*?)```/);
  if (fence) return fence[1].trim();
  return t;
}

// Find the first balanced {...} or [...] block, ignoring brackets in strings.
export function extractJsonString(text) {
  if (!text) return '';
  const s = String(text);
  let start = -1;
  for (let i = 0; i < s.length; i += 1) {
    if (s[i] === '{' || s[i] === '[') { start = i; break; }
  }
  if (start < 0) return '';
  const open = s[start];
  const close = open === '{' ? '}' : ']';
  let depth = 0;
  let inStr = false;
  let esc = false;
  for (let i = start; i < s.length; i += 1) {
    const ch = s[i];
    if (inStr) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === '"') inStr = false;
      continue;
    }
    if (ch === '"') { inStr = true; continue; }
    if (ch === open) depth += 1;
    else if (ch === close) {
      depth -= 1;
      if (depth === 0) return s.slice(start, i + 1);
    }
  }
  return s.slice(start); // unbalanced (likely truncated) — caller may repair
}

export function tryParseJson(text) {
  try { return JSON.parse(text); } catch (_e) { return null; }
}

// Best-effort repair of malformed/truncated model JSON. Throws if irreparable.
export function repairJson(text) {
  if (text == null) throw new Error('no content to parse');
  const t = stripFences(text);

  let parsed = tryParseJson(t);
  if (parsed !== null) return parsed;

  const candidate = extractJsonString(t) || t;
  parsed = tryParseJson(candidate);
  if (parsed !== null) return parsed;

  // Normalize curly quotes -> straight; remove JS comments; drop trailing commas.
  const fixed = candidate
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/\/\/[^\n\r]*/g, '')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/,(\s*[}\]])/g, '$1');
  parsed = tryParseJson(fixed);
  if (parsed !== null) return parsed;

  // Close a truncated structure, then retry.
  const closed = closeTruncated(fixed);
  parsed = tryParseJson(closed);
  if (parsed !== null) return parsed;

  parsed = tryParseJson(closed.replace(/,(\s*[}\]])/g, '$1'));
  if (parsed !== null) return parsed;

  throw new Error('could not repair JSON from model output');
}

function closeTruncated(s) {
  const stack = [];
  let inStr = false;
  let esc = false;
  for (let i = 0; i < s.length; i += 1) {
    const ch = s[i];
    if (inStr) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === '"') inStr = false;
      continue;
    }
    if (ch === '"') inStr = true;
    else if (ch === '{' || ch === '[') stack.push(ch);
    else if (ch === '}' || ch === ']') stack.pop();
  }
  let out = s;
  if (inStr) out += '"';
  out = out.replace(/,\s*$/, '');
  for (let i = stack.length - 1; i >= 0; i -= 1) {
    out += stack[i] === '{' ? '}' : ']';
  }
  return out;
}

// Coerce a value to a number in [lo,hi], rounding; returns `dflt` if unparseable.
export function coerceScore(v, lo = 1, hi = 5, dflt = 3) {
  const n = typeof v === 'number' ? v : parseFloat(String(v).replace(/[^0-9.\-]/g, ''));
  if (!Number.isFinite(n)) return dflt;
  return clamp(Math.round(n), lo, hi);
}
