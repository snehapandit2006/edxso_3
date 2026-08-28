// radar.js — hand-rolled, zero-dependency SVG competency radar.
//
// Pure rendering: given [{ name, score }] on a 1..scale axis it returns an SVG
// string (also injectable into a container). No libraries, no canvas — crisp at
// any size, and embeddable directly into the exported HTML/Markdown report.

const NS = 'http://www.w3.org/2000/svg';

function pt(cx, cy, r, angle) {
  return [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];
}

function polygon(points, attrs) {
  const pts = points.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  const a = Object.entries(attrs).map(([k, v]) => `${k}="${v}"`).join(' ');
  return `<polygon points="${pts}" ${a} />`;
}

// radarSVG({ items, scale, size, title }) -> SVG markup string.
export function radarSVG(opts = {}) {
  const items = (opts.items || []).filter((d) => d && d.name);
  const scale = opts.scale || 5;
  const W = opts.width || 460;
  const H = opts.height || 380;
  const cx = W / 2;
  const cy = H / 2 + 6;
  const R = Math.min(W, H) / 2 - 96;
  const N = Math.max(items.length, 3);
  const start = -Math.PI / 2; // first axis points up
  const rings = Math.min(scale, 5);

  if (!items.length) {
    return `<svg viewBox="0 0 ${W} ${H}" class="radar" role="img" aria-label="Empty radar">
      <text x="${cx}" y="${cy}" text-anchor="middle" class="radar-empty">No scores yet</text></svg>`;
  }

  const angles = items.map((_, i) => start + (i * 2 * Math.PI) / N);

  // --- concentric grid rings (as polygons) ---
  let gridEls = '';
  for (let ring = 1; ring <= rings; ring += 1) {
    const rr = (R * ring) / rings;
    const poly = angles.map((a) => pt(cx, cy, rr, a));
    gridEls += polygon(poly, {
      fill: ring === rings ? 'rgba(42,62,174,0.025)' : 'none',
      stroke: 'var(--line-2, #d5d8df)',
      'stroke-width': ring === rings ? 1.25 : 1,
      'stroke-opacity': ring === rings ? 1 : 0.7,
    });
  }

  // --- radial spokes + ring tick labels along the top axis ---
  let spokes = '';
  angles.forEach((a) => {
    const [x, y] = pt(cx, cy, R, a);
    spokes += `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="var(--line-2,#d5d8df)" stroke-width="1" stroke-opacity="0.6" />`;
  });
  let ticks = '';
  for (let ring = 1; ring <= rings; ring += 1) {
    const rr = (R * ring) / rings;
    const val = (scale * ring) / rings;
    ticks += `<text x="${cx + 5}" y="${(cy - rr + 3).toFixed(1)}" class="radar-tick">${Number.isInteger(val) ? val : val.toFixed(1)}</text>`;
  }

  // --- data polygon ---
  const dataPts = items.map((d, i) => {
    const v = d.score == null ? 0 : Math.max(0, Math.min(scale, d.score));
    const rr = (R * v) / scale;
    return pt(cx, cy, rr, angles[i]);
  });
  const dataPoly = polygon(dataPts, {
    fill: 'url(#radarFill)',
    stroke: 'var(--accent-600, #2a3eae)',
    'stroke-width': 2,
    'stroke-linejoin': 'round',
  });

  // --- vertices ---
  let dots = '';
  dataPts.forEach((p, i) => {
    const scored = items[i].score != null;
    dots += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${scored ? 4.5 : 3}" `
      + `fill="${scored ? 'var(--accent-600,#2a3eae)' : 'var(--ink-400,#9ca2b0)'}" `
      + `stroke="#ffffff" stroke-width="1.5" class="radar-dot" />`;
  });

  // --- axis labels (name + score) ---
  let labels = '';
  items.forEach((d, i) => {
    const a = angles[i];
    const [lx, ly] = pt(cx, cy, R + 26, a);
    const cos = Math.cos(a);
    let anchor = 'middle';
    if (cos > 0.3) anchor = 'start';
    else if (cos < -0.3) anchor = 'end';
    const name = d.name.length > 18 ? d.name.slice(0, 17) + '…' : d.name;
    const val = d.score == null ? '—' : (Number.isInteger(d.score) ? d.score : d.score.toFixed(1));
    labels += `<text x="${lx.toFixed(1)}" y="${(ly - 3).toFixed(1)}" text-anchor="${anchor}" class="radar-label">${escapeXml(name)}</text>`;
    labels += `<text x="${lx.toFixed(1)}" y="${(ly + 12).toFixed(1)}" text-anchor="${anchor}" class="radar-score">${val}<tspan class="radar-score-max"> / ${scale}</tspan></text>`;
  });

  return `<svg viewBox="0 0 ${W} ${H}" class="radar" role="img" aria-label="Competency radar chart">
  <defs>
    <radialGradient id="radarFill" cx="50%" cy="45%" r="65%">
      <stop offset="0%" stop-color="rgba(42,62,174,0.20)" />
      <stop offset="100%" stop-color="rgba(42,62,174,0.06)" />
    </radialGradient>
  </defs>
  <g class="radar-grid">${gridEls}${spokes}${ticks}</g>
  <g class="radar-data">${dataPoly}${dots}</g>
  <g class="radar-labels">${labels}</g>
</svg>`;
}

export function renderRadar(container, data, opts = {}) {
  if (!container) return;
  container.innerHTML = radarSVG(Object.assign({}, opts, { items: data }));
}

function escapeXml(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

export { NS };
