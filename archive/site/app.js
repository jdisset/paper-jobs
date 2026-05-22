// Biocompiler paper-archive static site. Preact + htm, no build.
import { h, render } from './vendor/preact.module.js';
import { useState, useEffect, useMemo } from './vendor/preact-hooks.module.js';
import htm from './vendor/htm.module.js';

const html = htm.bind(h);

const FINE_CLASSES = ['N', 'S', 'M', 'Lc', 'Lbl', 'Lbr'];
const METRIC_LABELS = {
  grid_nrmse: 'nRMSE',
  grid_rmse: 'RMSE',
  grid_r_squared: 'R²',
  grid_snr: 'SNR (dB)',
  kratio: 'kratio',
  excess_rmse_latent: 'excess (latent)',
  bias_mag_latent: 'bias mag (latent)',
  model_rmse_latent: 'model RMSE (latent)',
};

// ---- routing ----

function parseRoute() {
  const raw = location.hash.slice(1) || '/';
  const path = raw.split('?')[0];
  const queryStr = raw.includes('?') ? raw.split('?')[1] : '';
  const query = Object.fromEntries(new URLSearchParams(queryStr).entries());
  return { path, query };
}

function navigate(path, query = {}) {
  const q = new URLSearchParams(query).toString();
  location.hash = q ? `${path}?${q}` : path;
}

function useRoute() {
  const [route, setRoute] = useState(parseRoute());
  useEffect(() => {
    const onHash = () => setRoute(parseRoute());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);
  return route;
}

// ---- helpers ----

function fmt(v) {
  if (v == null) return '—';
  if (typeof v !== 'number') return String(v);
  const abs = Math.abs(v);
  if (abs === 0) return '0';
  if (abs < 0.001 || abs >= 10000) return v.toExponential(2);
  if (abs < 1) return v.toFixed(3);
  if (abs < 10) return v.toFixed(2);
  return v.toFixed(1);
}

function classOrder(slug) {
  // Lexical order in canonical class list for display sorting.
  const parsed = [];
  let rem = slug;
  const ordered = FINE_CLASSES.slice().sort((a, b) => b.length - a.length);
  while (rem) {
    let matched = false;
    for (const c of ordered) {
      if (rem.startsWith(c)) { parsed.push(c); rem = rem.slice(c.length); matched = true; break; }
    }
    if (!matched) rem = rem.slice(1);
  }
  return FINE_CLASSES.filter(c => parsed.includes(c));
}

function ImgOrMissing({ src, alt }) {
  const [failed, setFailed] = useState(false);
  if (failed) return html`<div class="panel missing">asset not yet rendered<br/><code>${src}</code></div>`;
  return html`<img src=${src} alt=${alt || ''} onError=${() => setFailed(true)} loading="lazy" />`;
}

// ---- top-level shell ----

function Header({ path }) {
  const links = [
    ['/networks', 'networks'],
    ['/models', 'models'],
    ['/design', 'design'],
    ['/analysis', 'analysis'],
  ];
  return html`
    <header class="site">
      <a class="brand" href="#/">Biocompiler Archive</a>
      <nav>
        ${links.map(([p, label]) => html`
          <a href=${`#${p}`} class=${path.startsWith(p) ? 'active' : ''}>${label}</a>
        `)}
      </nav>
    </header>
  `;
}

function App() {
  const [idx, setIdx] = useState(null);
  const [err, setErr] = useState(null);
  const route = useRoute();

  useEffect(() => {
    fetch('data/index.json')
      .then(r => { if (!r.ok) throw new Error(`fetch failed: ${r.status}`); return r.json(); })
      .then(setIdx)
      .catch(e => setErr(e.message));
  }, []);

  if (err) return html`<main><div class="error">Failed to load <code>data/index.json</code>: ${err}</div></main>`;
  if (!idx) return html`<main>Loading…</main>`;

  return html`
    <${Header} path=${route.path} />
    <main>
      <${Route} route=${route} idx=${idx} />
    </main>
  `;
}

function Route({ route, idx }) {
  const { path, query } = route;
  if (path === '/' || path === '') return html`<${Landing} idx=${idx} />`;
  if (path === '/networks') return html`<${NetworksList} idx=${idx} query=${query} />`;
  if (path.startsWith('/networks/')) return html`<${NetworkDetail} idx=${idx} id=${decodeURIComponent(path.slice('/networks/'.length))} />`;
  if (path === '/models') return html`<${ModelsGrid} idx=${idx} query=${query} />`;
  if (path.startsWith('/models/')) return html`<${ModelDetail} idx=${idx} slug=${decodeURIComponent(path.slice('/models/'.length))} />`;
  if (path.startsWith('/predictions/')) {
    const parts = path.slice('/predictions/'.length).split('/');
    return html`<${PredictionView} idx=${idx} model=${decodeURIComponent(parts[0] || '')} network=${decodeURIComponent(parts.slice(1).join('/'))} />`;
  }
  if (path === '/design') return html`<${DesignIndex} idx=${idx} />`;
  if (path.startsWith('/design/')) return html`<${DesignPage} idx=${idx} key2=${decodeURIComponent(path.slice('/design/'.length))} />`;
  if (path === '/analysis') return html`<${AnalysisPage} idx=${idx} />`;
  if (path.startsWith('/tours/')) return html`<${Tour} idx=${idx} tourKey=${decodeURIComponent(path.slice('/tours/'.length))} />`;
  return html`<div class="empty">Not found: <code>${path}</code></div>`;
}

// ---- Landing ----

function Landing({ idx }) {
  const m = idx.meta;
  const tourKeys = Object.keys(idx.tours || {});
  return html`
    <h1>${m.paper_title}</h1>
    <p class="lead">Browsable companion archive — networks, models, predictions, designed circuits.</p>

    <div class="tiles">
      <a class="tile" href="#/models">
        <span class="label">Model grid</span>
        <span class="desc">63 generalization models × 6 test classes. Interactive heatmap.</span>
        <span class="count">${idx.models.length} models · ${idx.heatmap.cells.length} cells</span>
      </a>
      <a class="tile" href="#/networks">
        <span class="label">Network corpus</span>
        <span class="desc">Experimental circuits, tagged by topology class (${FINE_CLASSES.join(', ')}).</span>
        <span class="count">${idx.networks.length} networks · ${idx.predictions.length} predictions</span>
      </a>
      <a class="tile" href="#/design">
        <span class="label">Designed circuits</span>
        <span class="desc">Three MIT-logo designs (I, T, M): target → recipe → measurement.</span>
        <span class="count">${Object.keys(idx.design || {}).length} designs</span>
      </a>
    </div>

    ${tourKeys.length ? html`
      <h3>Follow the paper</h3>
      <div class="tour-strip">
        ${tourKeys.map(k => html`
          <a class="tour-chip" href=${`#/tours/${k}`}>
            ${idx.tours[k].title || k}
          </a>
        `)}
      </div>
    ` : null}

    <h3>Build metadata</h3>
    <dl class="kv">
      <dt>build date</dt><dd>${m.build_date}</dd>
      <dt>networks</dt><dd>${idx.networks.length}</dd>
      <dt>models</dt><dd>${idx.models.length}</dd>
      <dt>predictions</dt><dd>${idx.predictions.length}</dd>
    </dl>
  `;
}

// ---- Networks ----

function NetworksList({ idx, query }) {
  const [search, setSearch] = useState('');
  const cls = query.class || 'all';
  const counts = useMemo(() => {
    const c = { all: idx.networks.length };
    for (const fc of FINE_CLASSES) c[fc] = 0;
    for (const n of idx.networks) for (const k of n.classes) c[k] = (c[k] || 0) + 1;
    return c;
  }, [idx]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return idx.networks.filter(n => {
      if (cls !== 'all' && !n.classes.includes(cls)) return false;
      if (q && !(n.experiment.toLowerCase().includes(q) || n.recipe_name.toLowerCase().includes(q))) return false;
      return true;
    });
  }, [idx, cls, search]);

  return html`
    <h1>Network corpus</h1>
    <p class="lead">Experimental circuits used as training and evaluation data. Tagged by topology class.</p>

    <div class="with-sidebar">
      <aside class="sidebar">
        <input class="search" placeholder="search…" value=${search} onInput=${e => setSearch(e.target.value)} />
        <div class="group">
          <div class="group-title">topology class</div>
          <button class=${`facet ${cls === 'all' ? 'active' : ''}`}
            onClick=${() => navigate('/networks', {})}>all <span class="badge">${counts.all}</span></button>
          ${FINE_CLASSES.map(c => html`
            <button class=${`facet ${cls === c ? 'active' : ''}`}
              onClick=${() => navigate('/networks', { class: c })}>
              <span class=${`chip ${c}`}>${c}</span> ${idx.topology_classes[c].label}
              <span class="badge">${counts[c] || 0}</span>
            </button>
          `)}
        </div>
      </aside>

      <section>
        ${filtered.length === 0 ? html`<div class="empty">No networks match.</div>` :
          html`<div class="card-grid">
            ${filtered.slice(0, 400).map(n => html`<${NetworkCard} n=${n} />`)}
          </div>
          ${filtered.length > 400 ? html`<p class="lead">…showing first 400 of ${filtered.length}.</p>` : null}
        `}
      </section>
    </div>
  `;
}

function NetworkCard({ n }) {
  return html`
    <a class="card" href=${`#/networks/${encodeURIComponent(n.id)}`}>
      <span class="name">${n.display_name}</span>
      <span class="meta">${n.experiment}</span>
      <span class="chips">
        ${n.classes.map(c => html`<span class=${`chip ${c}`}>${c}</span>`)}
      </span>
    </a>
  `;
}

function NetworkDetail({ idx, id }) {
  const net = idx.networks.find(n => n.id === id);
  if (!net) return html`<div class="empty">Network not found: <code>${id}</code></div>`;
  const preds = idx.predictions.filter(p => p.network === id);
  // "Best in-distribution" model: the smallest training scope that fully covers this network's class(es).
  // Prefer the full model SMLcLblLbrN as the canonical view; fall back to first available.
  const canonical = preds.find(p => p.model === 'SMLcLblLbrN') || preds[0];
  return html`
    <h1>${net.display_name}</h1>
    <p class="lead">
      <span>experiment: <code>${net.experiment}</code></span> ·
      ${net.classes.map(c => html`<span class=${`chip ${c}`}>${c} — ${idx.topology_classes[c].label}</span>`)}
    </p>

    ${canonical ? html`
      <h3>Canonical view — circuit + data + best prediction (${canonical.model})</h3>
      <div class="panel">
        <${ImgOrMissing} src=${canonical.asset} />
        <p style="font-size:12px;color:var(--muted);margin:0">
          ${Object.entries(canonical.metrics).slice(0, 6).map(([k, v]) =>
            html`<span style="margin-right:1rem">${METRIC_LABELS[k] || k}: ${fmt(v)}</span>`
          )}
        </p>
      </div>
    ` : html`
      <h3>Circuit + data</h3>
      <div class="row">
        <div class="panel"><span class="panel-title">circuit</span><${ImgOrMissing} src=${net.assets.circuit} /></div>
        <div class="panel"><span class="panel-title">data</span><${ImgOrMissing} src=${net.assets.data} /></div>
      </div>
    `}

    <h3>All predictions (${preds.length})</h3>
    ${preds.length === 0 ? html`<div class="empty">No predictions in index.</div>` :
      html`<${PredictionsTable} preds=${preds} hideNetwork=${true} />`}
  `;
}

// ---- Models / heatmap ----

function ModelsGrid({ idx, query }) {
  const metric = query.metric || idx.heatmap.metric || 'grid_nrmse';
  return html`
    <h1>Generalization model grid</h1>
    <p class="lead">63 models trained on every non-empty subset of the six topology classes. Each cell = median metric over networks in that test class. Click a cell to inspect the (model × class) predictions.</p>

    <${Heatmap} idx=${idx} metric=${metric} />

    <h3>All models</h3>
    <div class="card-grid">
      ${idx.models.map(m => html`
        <a class="card" href=${`#/models/${encodeURIComponent(m.slug)}`}>
          <span class="name">${m.slug}</span>
          <span class="chips">
            ${m.scope.map(c => html`<span class=${`chip ${c}`}>${c}</span>`)}
          </span>
        </a>
      `)}
    </div>
  `;
}

function Heatmap({ idx, metric }) {
  const [drawer, setDrawer] = useState(null);

  const cells = idx.heatmap.cells.filter(c => true);
  const cellMap = useMemo(() => {
    const m = new Map();
    for (const c of cells) m.set(`${c.row}|${c.col}`, c);
    return m;
  }, [cells]);

  // Color scale: log + clamp. Lower nRMSE = better = lighter.
  const values = cells.map(c => c.value).filter(v => v != null && v > 0);
  const lo = Math.min(...values);
  const hi = Math.max(...values);

  function colorFor(v) {
    if (v == null) return '#f4f4f4';
    const t = (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo) + 1e-9);
    const c = Math.round(255 - 200 * Math.max(0, Math.min(1, t)));
    // monotone red ramp: low=light, high=dark red
    return `rgb(${c}, ${Math.round(c * 0.6)}, ${Math.round(c * 0.6)})`;
  }

  const cols = idx.heatmap.cols;
  const rows = idx.heatmap.rows;
  const cellW = 50;
  const cellH = 16;
  const padL = 130;
  const padT = 70;
  const w = padL + cellW * cols.length + 20;
  const hgt = padT + cellH * rows.length + 20;

  function handleCell(row, col) {
    const cell = cellMap.get(`${row}|${col}`);
    if (!cell) return;
    setDrawer({ row, col, cell });
  }

  return html`
    <div class="heatmap-controls">
      <span>metric:</span>
      <select onChange=${e => navigate('/models', { metric: e.target.value })} value=${metric}>
        ${['grid_nrmse', 'grid_rmse', 'bias_mag_latent', 'excess_rmse_latent', 'kratio'].map(m =>
          html`<option value=${m}>${METRIC_LABELS[m] || m}</option>`
        )}
      </select>
      <span style="color:var(--muted)">(median over networks per cell)</span>
    </div>

    <div class="heatmap-wrap">
      <svg class="heatmap" width=${w} height=${hgt} viewBox=${`0 0 ${w} ${hgt}`}>
        ${cols.map((c, i) => html`
          <text x=${padL + i * cellW + cellW / 2} y=${padT - 8} text-anchor="middle" font-weight="600">${c}</text>
          <text x=${padL + i * cellW + cellW / 2} y=${padT - 22} text-anchor="middle" class="muted" font-size="9">${idx.topology_classes[c]?.label || ''}</text>
        `)}
        ${rows.map((r, j) => html`
          <text x=${padL - 8} y=${padT + j * cellH + cellH / 2 + 3} text-anchor="end" font-family="ui-monospace">${r}</text>
        `)}
        ${rows.map((r, j) => cols.map((c, i) => {
          const cell = cellMap.get(`${r}|${c}`);
          const v = cell?.value;
          const tip = cell ? `${r} → ${c}\n${METRIC_LABELS[metric] || metric}: ${fmt(v)}\nn = ${cell.n}` : `${r} → ${c}\n(no data)`;
          return html`
            <g onClick=${() => handleCell(r, c)}>
              <rect class="cell" x=${padL + i * cellW} y=${padT + j * cellH}
                width=${cellW - 1} height=${cellH - 1}
                fill=${colorFor(v)}>
                <title>${tip}</title>
              </rect>
              ${v != null ? html`
                <text x=${padL + i * cellW + cellW / 2} y=${padT + j * cellH + cellH / 2 + 3}
                  text-anchor="middle" font-size="9" fill=${v != null && v > (lo + hi) / 2 ? '#fff' : '#333'}
                  style="pointer-events:none">${fmt(v)}</text>
              ` : null}
            </g>
          `;
        }))}
      </svg>
    </div>

    ${drawer ? html`<${CellDrawer} idx=${idx} drawer=${drawer} onClose=${() => setDrawer(null)} />` : null}
  `;
}

function CellDrawer({ idx, drawer, onClose }) {
  const { row, col, cell } = drawer;
  const matching = idx.predictions.filter(p => {
    if (p.model !== row) return false;
    const net = idx.networks.find(n => n.id === p.network);
    return net?.classes.includes(col);
  });
  return html`
    <div class="drawer-bg" onClick=${onClose}></div>
    <div class="drawer">
      <button class="close" onClick=${onClose}>✕</button>
      <h2>model <code>${row}</code>  → class <span class=${`chip ${col}`}>${col}</span></h2>
      <dl class="kv">
        <dt>metric</dt><dd>${METRIC_LABELS[idx.heatmap.metric] || idx.heatmap.metric}: ${fmt(cell.value)}</dd>
        <dt>n networks</dt><dd>${cell.n}</dd>
      </dl>
      <p>
        <a href=${`#/models/${encodeURIComponent(row)}`}>→ open model page</a>
      </p>
      <h3>Predictions in cell</h3>
      <${PredictionsTable} preds=${matching} hideNetwork=${false} limit=${20} />
      ${matching.length > 20 ? html`<p class="lead">…and ${matching.length - 20} more.</p>` : null}
    </div>
  `;
}

function ModelDetail({ idx, slug }) {
  const m = idx.models.find(x => x.slug === slug);
  if (!m) return html`<div class="empty">Model not found: <code>${slug}</code></div>`;
  const preds = idx.predictions.filter(p => p.model === slug);
  const byClass = useMemo(() => {
    const g = {};
    for (const p of preds) {
      const n = idx.networks.find(x => x.id === p.network);
      const c = n?.classes[0] || '?';
      g[c] = (g[c] || []);
      g[c].push(p);
    }
    return g;
  }, [idx, slug]);
  return html`
    <h1>Model <code>${slug}</code></h1>
    <p class="lead">
      training scope: ${m.scope.map(c => html`<span class=${`chip ${c}`}>${c}</span>`)}  ·
      ${preds.length} predictions
    </p>

    <dl class="kv">
      <dt>pickle</dt><dd><code>paper-jobs/models/${m.asset}</code></dd>
      <dt>scope</dt><dd>${m.scope.join(', ')}</dd>
    </dl>

    ${FINE_CLASSES.map(c => byClass[c] ? html`
      <h3>${idx.topology_classes[c].label} (${c}) — ${byClass[c].length}</h3>
      <${PredictionsTable} preds=${byClass[c]} hideNetwork=${false} limit=${50} />
    ` : null)}
  `;
}

function PredictionsTable({ preds, hideNetwork, limit }) {
  if (!preds.length) return html`<div class="empty">No predictions.</div>`;
  const shown = limit ? preds.slice(0, limit) : preds;
  return html`
    <table class="metrics">
      <thead>
        <tr>
          ${hideNetwork ? null : html`<th>network</th>`}
          <th>model</th>
          <th>nRMSE</th>
          <th>R²</th>
          <th>excess(L)</th>
          <th>bias(L)</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${shown.map(p => html`
          <tr>
            ${hideNetwork ? null : html`<td><a href=${`#/networks/${encodeURIComponent(p.network)}`}>${p.network}</a></td>`}
            <td><a href=${`#/models/${encodeURIComponent(p.model)}`}>${p.model}</a></td>
            <td>${fmt(p.metrics.grid_nrmse)}</td>
            <td>${fmt(p.metrics.grid_r_squared)}</td>
            <td>${fmt(p.metrics.excess_rmse_latent)}</td>
            <td>${fmt(p.metrics.bias_mag_latent)}</td>
            <td><a href=${`#/predictions/${encodeURIComponent(p.model)}/${encodeURIComponent(p.network)}`}>→</a></td>
          </tr>
        `)}
      </tbody>
    </table>
  `;
}

function PredictionView({ idx, model, network }) {
  const m = idx.models.find(x => x.slug === model);
  const net = idx.networks.find(x => x.id === network);
  const pred = idx.predictions.find(p => p.model === model && p.network === network);
  if (!m || !net) return html`<div class="empty">Not found: <code>${model}</code> × <code>${network}</code></div>`;
  return html`
    <h1><code>${model}</code> predicts <code>${net.display_name}</code></h1>
    <p class="lead">
      <a href=${`#/models/${encodeURIComponent(model)}`}>← model</a>  ·
      <a href=${`#/networks/${encodeURIComponent(network)}`}>← network</a>  ·
      ${net.classes.map(c => html`<span class=${`chip ${c}`}>${c}</span>`)}
    </p>

    <div class="row">
      <div class="panel">
        <span class="panel-title">circuit</span>
        <${ImgOrMissing} src=${net.assets.circuit} />
      </div>
      <div class="panel">
        <span class="panel-title">measured (ground truth)</span>
        <${ImgOrMissing} src=${net.assets.data} />
      </div>
      <div class="panel">
        <span class="panel-title">prediction</span>
        <${ImgOrMissing} src=${pred?.asset || `assets/predictions/${model}/${network}.png`} />
      </div>
    </div>

    ${pred ? html`
      <h3>Metrics</h3>
      <table class="metrics" style="max-width:480px">
        <tbody>
          ${Object.entries(pred.metrics).map(([k, v]) => html`
            <tr><td style="color:var(--muted)">${METRIC_LABELS[k] || k}</td><td>${fmt(v)}</td></tr>
          `)}
        </tbody>
      </table>
      ${pred.model_signature ? html`<p class="lead">model signature: <code>${pred.model_signature}</code></p>` : null}
    ` : html`<div class="empty">No prediction in index for this pair.</div>`}
  `;
}

// ---- Design ----

function DesignIndex({ idx }) {
  const keys = Object.keys(idx.design || {});
  if (!keys.length) return html`<div class="empty">No design runs in index.</div>`;
  return html`
    <h1>Designed circuits</h1>
    <p class="lead">Three target patterns. Each target was inverted by the trained model into a buildable genetic recipe, then built and measured experimentally.</p>
    <div class="tiles">
      ${keys.map(k => html`
        <a class="tile" href=${`#/design/${k}`}>
          <span class="label">${idx.design[k].label}</span>
          <span class="desc">target → designed circuit → measurement</span>
        </a>
      `)}
    </div>
  `;
}

function DesignPage({ idx, key2 }) {
  const d = idx.design?.[key2];
  if (!d) return html`<div class="empty">Design not found: <code>${key2}</code></div>`;
  // mit_m ships circuit/network/prediction PNGs; mit_i, mit_t only ship a summary PNG.
  const hasDetailed = d.assets && (d.assets.circuit || d.assets.prediction);
  const a = (name) => (d.assets && d.assets[name]) || `assets/design/${key2}/${name}.png`;
  return html`
    <h1>${d.label}</h1>
    <p class="lead"><a href="#/design">← all designs</a></p>

    ${hasDetailed ? html`
      <h3>Designed circuit → measurement</h3>
      <div class="row">
        <div class="panel">
          <span class="panel-title">designed circuit</span>
          <${ImgOrMissing} src=${a('circuit')} />
        </div>
        <div class="panel">
          <span class="panel-title">predicted output</span>
          <${ImgOrMissing} src=${a('prediction')} />
        </div>
        <div class="panel">
          <span class="panel-title">measured output</span>
          <${ImgOrMissing} src=${a('validation')} />
        </div>
      </div>
      ${d.assets?.network ? html`
        <h3>Compute graph</h3>
        <div class="panel"><${ImgOrMissing} src=${d.assets.network} /></div>
      ` : null}
    ` : html`
      <h3>Designed circuit (summary)</h3>
      <div class="row">
        <div class="panel">
          <span class="panel-title">design summary</span>
          <${ImgOrMissing} src=${a('summary')} />
        </div>
        <div class="panel">
          <span class="panel-title">measured vs predicted</span>
          <${ImgOrMissing} src=${a('validation')} />
        </div>
      </div>
    `}

    <h3>Source artifacts</h3>
    <dl class="kv">
      ${d.source.summary_pdf ? html`<dt>summary PDF</dt><dd><code>${shorten(d.source.summary_pdf)}</code></dd>` : null}
      ${d.source.recipe_yaml ? html`<dt>recipe YAML</dt><dd><code>${shorten(d.source.recipe_yaml)}</code></dd>` : null}
      ${d.source.validation_pdf ? html`<dt>validation PDF</dt><dd><code>${shorten(d.source.validation_pdf)}</code></dd>` : null}
    </dl>
  `;
}

function shorten(p) {
  if (!p) return '';
  const idx = p.indexOf('paper-jobs/');
  return idx >= 0 ? p.slice(idx) : p;
}

// ---- Analysis ----

function AnalysisPage({ idx }) {
  return html`
    <h1>Generalization analysis</h1>
    <p class="lead">Static figures from <code>paper-jobs/analysis/generalization/</code>. The interactive heatmap lives under <a href="#/models">/models</a>.</p>

    <h3>Heatmaps (full view)</h3>
    <div class="row">
      <div class="panel"><span class="panel-title">absolute nRMSE</span><${ImgOrMissing} src="assets/analysis/heatmap_abs_full_regression.svg" /></div>
      <div class="panel"><span class="panel-title">deviation from mean</span><${ImgOrMissing} src="assets/analysis/heatmap_dev_mean_full_regression.svg" /></div>
      <div class="panel"><span class="panel-title">deviation from best</span><${ImgOrMissing} src="assets/analysis/heatmap_dev_best_full_regression.svg" /></div>
    </div>

    <h3>Class-summary heatmaps</h3>
    <div class="row">
      <div class="panel"><span class="panel-title">class abs</span><${ImgOrMissing} src="assets/analysis/heatmap_class_abs_full_regression.png" /></div>
      <div class="panel"><span class="panel-title">class devmean</span><${ImgOrMissing} src="assets/analysis/heatmap_class_devmean_full_regression.png" /></div>
      <div class="panel"><span class="panel-title">class devfull</span><${ImgOrMissing} src="assets/analysis/heatmap_class_devfull_full_regression.png" /></div>
    </div>

    <h3>Shapley contribution</h3>
    <div class="row">
      <div class="panel"><span class="panel-title">detail</span><${ImgOrMissing} src="assets/analysis/shapley_detail_full_regression.svg" /></div>
      <div class="panel"><span class="panel-title">excl</span><${ImgOrMissing} src="assets/analysis/shapley_excl_full_regression.svg" /></div>
      <div class="panel"><span class="panel-title">simple</span><${ImgOrMissing} src="assets/analysis/shapley_simple_full_regression.svg" /></div>
    </div>
  `;
}

// ---- Tour ----

function Tour({ idx, tourKey }) {
  const t = idx.tours?.[tourKey];
  if (!t) return html`<div class="empty">Tour not found: <code>${tourKey}</code></div>`;
  return html`
    <h1>${t.title || key}</h1>
    ${t.intro ? html`<p class="lead">${t.intro}</p>` : null}
    <ol class="tour-steps">
      ${(t.steps || []).map(s => html`
        <li>
          <div>
            <p class="caption">${s.caption}</p>
            <p class="link"><a href=${`#${s.link}`}>${s.link}</a></p>
          </div>
        </li>
      `)}
    </ol>
  `;
}

// ---- mount ----

render(h(App, null), document.getElementById('app'));
