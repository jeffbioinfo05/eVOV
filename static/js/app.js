/* ============================================================
   RADAGAST — app.js
   Frontend logic: map, predictions, group filter tabs,
   species cards, detail modal, list validator.
   ============================================================ */

'use strict';

// ── State ────────────────────────────────────────────────────
const state = {
  allSpecies:    [],   // full unfiltered result from last prediction
  activeGroup:   'all',
  activeHabitat: 'all',
  lastQuery:     null,
  marker:        null,
  radiusCircle:  null,
};

// ── Group colours (mirrors CSS vars) ─────────────────────────
const GROUP_COLOR = {
  Mammals:    '#4ade80',
  Birds:      '#38bdf8',
  Reptiles:   '#fbbf24',
  Amphibians: '#a78bfa',
  Fish:       '#2dd4bf',
};
const GROUP_EMOJI = {
  Mammals:'🦣', Birds:'🐦', Reptiles:'🦎', Amphibians:'🐸', Fish:'🐟',
};

// ── Map init ──────────────────────────────────────────────────
const map = L.map('map', { zoomControl: true, attributionControl: true }).setView([-15, -55], 4);

L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
  attribution: '© OpenStreetMap © CARTO',
  maxZoom: 18,
}).addTo(map);

map.on('click', (e) => {
  document.getElementById('lat').value = e.latlng.lat.toFixed(5);
  document.getElementById('lon').value = e.latlng.lng.toFixed(5);
  updateMapMarker(e.latlng.lat, e.latlng.lng);
  document.getElementById('map-coords').textContent =
    `${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`;
});

map.on('mousemove', (e) => {
  document.getElementById('map-coords').textContent =
    `${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`;
});

function updateMapMarker(lat, lon) {
  if (state.marker)      { map.removeLayer(state.marker); }
  if (state.radiusCircle){ map.removeLayer(state.radiusCircle); }

  const radius = parseInt(document.getElementById('radius').value, 10) * 1000;

  state.marker = L.circleMarker([lat, lon], {
    radius: 7, color: '#38bdf8', fillColor: '#38bdf8', fillOpacity: 0.9, weight: 2,
  }).addTo(map).bindPopup(`<b>${lat.toFixed(4)}, ${lon.toFixed(4)}</b>`);

  state.radiusCircle = L.circle([lat, lon], {
    radius, color: '#38bdf8', fillColor: '#38bdf8', fillOpacity: 0.05, weight: 1.5,
    dashArray: '6 5',
  }).addTo(map);
}

// ── Slider labels ─────────────────────────────────────────────
document.getElementById('radius').addEventListener('input', function () {
  document.getElementById('radius-val').textContent = this.value;
  const lat = parseFloat(document.getElementById('lat').value);
  const lon = parseFloat(document.getElementById('lon').value);
  if (!isNaN(lat) && !isNaN(lon)) updateMapMarker(lat, lon);
});

document.getElementById('top').addEventListener('input', function () {
  const v = parseInt(this.value, 10);
  document.getElementById('top-val').textContent = v >= 500 ? 'All' : v;
  // re-render filtered list if results already loaded
  if (state.allSpecies.length) renderFiltered();
});

// ── Group tabs ─────────────────────────────────────────────────
document.querySelectorAll('.gtab').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.gtab').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    state.activeGroup = btn.dataset.group;
    if (state.allSpecies.length) renderFiltered();
  });
});

// ── Habitat radio ──────────────────────────────────────────────
document.querySelectorAll('input[name="habitat"]').forEach(r => {
  r.addEventListener('change', () => {
    state.activeHabitat = r.value;
    if (state.allSpecies.length) renderFiltered();
  });
});

// ── RUN PREDICTION ─────────────────────────────────────────────
document.getElementById('run-btn').addEventListener('click', runPrediction);

async function runPrediction() {
  const lat    = parseFloat(document.getElementById('lat').value);
  const lon    = parseFloat(document.getElementById('lon').value);
  const radius = parseInt(document.getElementById('radius').value, 10);

  if (isNaN(lat) || isNaN(lon)) {
    showStatus('error', 'Enter valid coordinates first.');
    return;
  }

  // Server always returns all geographically-filtered species;
  // top-N and group/habitat filtering are applied client-side on the full set.
  const params = new URLSearchParams({ lat, lon, radius, group: 'all', habitat: 'all' });
  const url = `/api/predict?${params}`;

  setRunning(true);
  showStatus('loading', 'Querying GBIF occurrence records…');
  updateMapMarker(lat, lon);
  map.setView([lat, lon], Math.max(map.getZoom(), 5));

  try {
    const res = await fetch(url);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `HTTP ${res.status}`);
    }
    const data = await res.json();
    state.allSpecies = data.species || [];
    state.lastQuery  = data;
    renderResults(data);
    showStatus('success', `${data.n_species_returned} species returned (${data.data_source === 'gbif' ? 'GBIF' : 'DB fallback'})`);
  } catch (e) {
    showStatus('error', `Error: ${e.message}`);
    setRunning(false);
    return;
  }
  setRunning(false);
}

function setRunning(running) {
  const btn = document.getElementById('run-btn');
  btn.disabled = running;
  btn.textContent = running ? '⏳ Running…' : '⚗️  Run Prediction';
}

// ── Render full results (first call) ──────────────────────────
function renderResults(data) {
  // meta bar
  const q = data.query || {};
  document.getElementById('results-meta').classList.remove('hidden');
  document.getElementById('results-meta').innerHTML =
    `<strong>${q.lat_dms || q.lat}  ${q.lon_dms || q.lon}</strong> &nbsp;·&nbsp; ` +
    `radius ${q.radius_km} km &nbsp;·&nbsp; ` +
    `${state.allSpecies.length} species after geographic filter`;

  // export button
  document.getElementById('export-btn').classList.remove('hidden');

  renderGroupBar(state.allSpecies);
  renderFiltered();
}

// ── Render group distribution chips ───────────────────────────
function renderGroupBar(species) {
  const bar = document.getElementById('group-bar');
  const counts = {};
  species.forEach(s => { counts[s.group] = (counts[s.group] || 0) + 1; });

  const chips = Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .map(([grp, n]) => {
      const cls = 'gbar-chip gbar-' + grp.toLowerCase();
      return `<span class="${cls}" data-grp="${grp}" title="Filter: ${grp}">${GROUP_EMOJI[grp] || ''} ${grp} <b>${n}</b></span>`;
    }).join('');

  // Add "All" chip
  const allChip = `<span class="gbar-chip" data-grp="all" style="color:#64748b;background:rgba(100,116,139,.1)" title="Show all groups">All <b>${species.length}</b></span>`;
  bar.innerHTML = allChip + chips;
  bar.classList.remove('hidden');

  // Click to filter
  bar.querySelectorAll('.gbar-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      state.activeGroup = chip.dataset.grp;
      // sync tabs
      document.querySelectorAll('.gtab').forEach(b => {
        b.classList.toggle('active', b.dataset.group === state.activeGroup);
      });
      renderFiltered();
    });
  });
}

// ── Apply client-side filters and render list ─────────────────
function renderFiltered() {
  let list = state.allSpecies;

  // Group filter
  if (state.activeGroup && state.activeGroup !== 'all') {
    list = list.filter(s => s.group === state.activeGroup);
  }

  // Habitat filter
  if (state.activeHabitat === 'aquatic') {
    list = list.filter(s => s.habitat === 'aquatic' || s.aquatic_score >= 3);
  } else if (state.activeHabitat === 'terrestrial') {
    list = list.filter(s => s.habitat !== 'aquatic');
  }

  // Top N (slider)
  const topVal = parseInt(document.getElementById('top').value, 10);
  if (topVal < 500) list = list.slice(0, topVal);

  renderCards(list);
}

// ── Render species cards ──────────────────────────────────────
function renderCards(species) {
  const container = document.getElementById('results-list');
  if (!species.length) {
    container.innerHTML = `<div class="empty-state"><div class="empty-icon">🔍</div><p>No species match the current filters.</p></div>`;
    return;
  }
  container.innerHTML = species.map((sp, i) => cardHTML(sp, i + 1)).join('');

  container.querySelectorAll('.species-card').forEach((el, i) => {
    el.addEventListener('click', () => openModal(species[i]));
  });
}

function scoreClass(score) {
  if (score >= 70) return 'sc-h';
  if (score >= 40) return 'sc-m';
  return 'sc-l';
}

function groupDotClass(grp) {
  return `gdot-${(grp||'').toLowerCase()}` in {'gdot-mammals':1,'gdot-birds':1,'gdot-reptiles':1,'gdot-amphibians':1,'gdot-fish':1}
    ? `gdot-${grp.toLowerCase()}` : 'gdot-default';
}

function iucnClass(iucn) {
  const map = {LC:'iucn-lc',NT:'iucn-nt',VU:'iucn-vu',EN:'iucn-en',CR:'iucn-cr',DD:'iucn-dd'};
  return map[iucn] || 'iucn-ne';
}

function probClass(label) {
  if (!label) return 'prob-nd';
  const l = label.toLowerCase();
  if (l.includes('very likely'))   return 'prob-vl';
  if (l.includes('likely'))        return 'prob-l';
  if (l.includes('possible'))      return 'prob-p';
  if (l.includes('very unlikely')) return 'prob-vu';
  if (l.includes('unlikely'))      return 'prob-u';
  return 'prob-nd';
}

function cardHTML(sp, rank) {
  const sc  = sp.detection_score || 0;
  const cls = scoreClass(sc);
  const pct = sc.toFixed(0);
  const iucn = sp.iucn_status || 'NE';
  const habCls = sp.habitat === 'aquatic' ? 'hab-aquatic' : 'hab-terrestrial';
  const occ = sp.occurrence_count ? `${sp.occurrence_count.toLocaleString()} occ.` : '';
  const commonPt = sp.common_name_pt || '';
  const commonEn = sp.common_name_en || '';
  const commonLabel = commonPt ? commonPt : commonEn;
  const grpDot = groupDotClass(sp.group);

  return `
    <div class="species-card">
      <div class="sp-rank">${rank}</div>
      <div class="sp-body">
        <div class="sp-name">${sp.species}</div>
        <div class="sp-common">${commonLabel}${commonPt && commonEn ? ` · ${commonEn}` : ''}</div>
        <div class="sp-tags">
          <span class="group-dot ${grpDot}"></span>
          <span class="sp-family">${sp.family || sp.group || ''}</span>
          <span class="badge ${iucnClass(iucn)}">${iucn}</span>
          <span class="badge hab-badge ${habCls}">${sp.habitat || ''}</span>
          ${occ ? `<span class="occ-tag">${occ}</span>` : ''}
        </div>
      </div>
      <div class="sp-score-col">
        <span class="sp-score-val ${cls}">${pct}</span>
        <div class="score-bar-bg"><div class="score-bar ${cls}" style="width:${pct}%"></div></div>
      </div>
    </div>`;
}

// ── DETAIL MODAL ──────────────────────────────────────────────
function openModal(sp) {
  const sc   = sp.detection_score || 0;
  const cls  = scoreClass(sc);
  const iucn = sp.iucn_status || 'NE';
  const comps = sp.score_components || {};
  const groupColor = GROUP_COLOR[sp.group] || '#64748b';

  const compKeys = {
    occurrence: 'Occurrence freq.',
    aquatic:    'Aquatic assoc.',
    drinking:   'Water visits',
    body_mass:  'Body mass',
    iucn:       'Threat correction',
  };

  const compRows = Object.entries(compKeys).map(([k, lbl]) => {
    const val = comps[k] ?? 0;
    return `
      <div class="comp-row">
        <span class="comp-lbl">${lbl}</span>
        <div class="comp-track"><div class="comp-fill" style="width:${Math.min(val,100)}%"></div></div>
        <span class="comp-val">${val.toFixed(1)}</span>
      </div>`;
  }).join('');

  const tableRows = [
    ['Group',   `${GROUP_EMOJI[sp.group]||''} ${sp.group}`],
    ['Order',   sp.order || '—'],
    ['Family',  sp.family || '—'],
    ['Habitat', sp.habitat || '—'],
    ['Body mass', sp.body_mass_kg != null ? `${sp.body_mass_kg} kg` : '—'],
    ['Aquatic score', `${sp.aquatic_score ?? '—'} / 5`],
    ['Drinking score',`${sp.drinking_score ?? '—'} / 5`],
    ['Region',  sp.americas_region || '—'],
    ['GBIF occurrences', sp.occurrence_count != null ? sp.occurrence_count.toLocaleString() : '—'],
    ['Common name (PT)', sp.common_name_pt || '—'],
    ['Common name (EN)', sp.common_name_en || '—'],
  ].map(([k,v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join('');

  document.getElementById('modal-body').innerHTML = `
    <div class="sp-name" style="font-style:italic;font-size:19px;font-weight:600;margin-bottom:3px">${sp.species}</div>
    <div class="modal-common">${sp.common_name_pt ? sp.common_name_pt + (sp.common_name_en ? ' · ' + sp.common_name_en : '') : sp.common_name_en || ''}</div>

    <div class="modal-score-row">
      <div>
        <div class="modal-big-score ${cls}">${sc.toFixed(1)}</div>
        <div class="modal-score-lbl">Detection Score</div>
      </div>
      <div style="flex:1">
        <div class="score-bar-bg" style="height:6px;margin-bottom:6px">
          <div class="score-bar ${cls}" style="width:${sc}%"></div>
        </div>
        <div style="font-size:11px;color:var(--muted)">Score reflects detection probability in water-based samples near the query location</div>
      </div>
    </div>

    <div class="modal-badges">
      <span class="badge ${iucnClass(iucn)}">${iucn}</span>
      <span class="badge hab-badge ${sp.habitat==='aquatic'?'hab-aquatic':'hab-terrestrial'}">${sp.habitat||''}</span>
      <span class="badge" style="background:rgba(100,116,139,.1);color:${groupColor}">${sp.group||''}</span>
    </div>

    <div class="sec-label">Ecology</div>
    <table class="modal-tbl">${tableRows}</table>

    <div class="sec-label">Score Components</div>
    <div class="comp-rows">${compRows}</div>

    ${sp.detect_notes ? `<div class="modal-notes">📝 ${sp.detect_notes}</div>` : ''}
  `;

  document.getElementById('modal').classList.remove('hidden');
}

document.getElementById('modal-close').addEventListener('click', () => {
  document.getElementById('modal').classList.add('hidden');
});
document.getElementById('modal-bg').addEventListener('click', () => {
  document.getElementById('modal').classList.add('hidden');
});

// ── CSV EXPORT ────────────────────────────────────────────────
document.getElementById('export-btn').addEventListener('click', () => {
  if (!state.allSpecies.length) return;

  // Export what is currently filtered
  let list = state.allSpecies;
  if (state.activeGroup !== 'all') list = list.filter(s => s.group === state.activeGroup);
  if (state.activeHabitat === 'aquatic')     list = list.filter(s => s.habitat==='aquatic' || s.aquatic_score>=3);
  if (state.activeHabitat === 'terrestrial') list = list.filter(s => s.habitat!=='aquatic');
  const topVal = parseInt(document.getElementById('top').value, 10);
  if (topVal < 500) list = list.slice(0, topVal);

  const cols = ['rank','species','common_name_en','common_name_pt','group','order','family',
                'detection_score','iucn_status','habitat','occurrence_count','body_mass_kg',
                'aquatic_score','drinking_score','americas_region','detect_notes'];
  const header = cols.join(',');
  const rows = list.map((sp, i) => {
    const row = {...sp, rank: i+1};
    return cols.map(c => {
      const v = row[c] ?? '';
      return typeof v === 'string' && v.includes(',') ? `"${v}"` : v;
    }).join(',');
  });

  const blob = new Blob([header + '\n' + rows.join('\n')], {type:'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  const q = state.lastQuery?.query || {};
  a.download = `radagast_${(q.lat||0).toFixed(2)}_${(q.lon||0).toFixed(2)}.csv`;
  a.click();
  URL.revokeObjectURL(a.href);
});

// ── STATUS HELPER ─────────────────────────────────────────────
function showStatus(type, msg) {
  const el = document.getElementById('status');
  el.className = `status ${type}`;
  el.textContent = msg;
  el.classList.remove('hidden');
}

// ── FILE UPLOAD + LIST VALIDATION ────────────────────────────
document.getElementById('list-file').addEventListener('change', function () {
  const name = this.files[0]?.name || 'Choose .txt file';
  document.getElementById('upload-text').textContent = name;
  document.getElementById('validate-btn').disabled = !this.files[0];
});

document.getElementById('validate-btn').addEventListener('click', runValidation);

async function runValidation() {
  const fileInput = document.getElementById('list-file');
  const file = fileInput.files[0];
  if (!file) return;

  const lat = parseFloat(document.getElementById('lat').value);
  const lon = parseFloat(document.getElementById('lon').value);
  if (isNaN(lat) || isNaN(lon)) {
    alert('Set coordinates before validating a list.');
    return;
  }

  openValModal('<div class="val-loading">⏳ Validating species list against GBIF…<br><span style="opacity:.6;font-size:10px">This may take a minute for large lists</span></div>');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch(`/api/validate-list?lat=${lat}&lon=${lon}`, {
      method: 'POST', body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(()=>({}));
      throw new Error(err.error || `HTTP ${res.status}`);
    }
    const data = await res.json();
    renderValResults(data, lat, lon);
  } catch (e) {
    openValModal(`<div style="color:var(--red);padding:20px">Error: ${e.message}</div>`);
  }
}

function renderValResults(data, lat, lon) {
  const results = data.results || [];
  if (!results.length) {
    openValModal('<div style="padding:20px;color:var(--muted)">No valid species found in the uploaded file.</div>');
    return;
  }

  const rows = results.map(r => {
    const pc = probClass(r.probability_label);
    const dist = r.nearest_distance_km != null
      ? `<span class="dist-val">${r.nearest_distance_km.toLocaleString()} km</span>`
      : '<span class="dist-val" style="opacity:.4">—</span>';
    const geo  = r.geographically_compatible
      ? '<span style="color:var(--green);font-size:12px">✓</span>'
      : '<span style="color:var(--red);font-size:12px">✗</span>';
    const common = r.common_name_pt || r.common_name_en || '';
    return `
      <tr>
        <td><em>${r.species}</em><br><span style="font-size:10px;color:var(--muted)">${common}</span></td>
        <td>${r.group || '—'}</td>
        <td><span class="badge ${iucnClass(r.iucn_status)}">${r.iucn_status||'NE'}</span></td>
        <td>${dist}</td>
        <td>${geo}</td>
        <td><span class="prob-badge ${pc}">${r.probability_label}</span></td>
        <td style="font-family:var(--font-mono);font-size:10px;color:var(--sub)">${(r.occurrence_score*100).toFixed(0)}%</td>
      </tr>`;
  }).join('');

  const html = `
    <div class="val-title-lg">📋 List Validation Results</div>
    <div class="val-subtitle">
      ${data.n_processed} species · Location: ${lat.toFixed(4)}, ${lon.toFixed(4)} ·
      Nearest-occurrence probability from GBIF
    </div>
    <table class="val-table">
      <thead>
        <tr>
          <th>Species</th>
          <th>Group</th>
          <th>IUCN</th>
          <th>Nearest occ.</th>
          <th>In range</th>
          <th>Probability</th>
          <th>Score</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;

  openValModal(html);
}

function openValModal(html) {
  document.getElementById('val-modal-body').innerHTML = html;
  document.getElementById('val-modal').classList.remove('hidden');
}

document.getElementById('val-modal-close').addEventListener('click', () => {
  document.getElementById('val-modal').classList.add('hidden');
});
document.getElementById('val-modal-bg').addEventListener('click', () => {
  document.getElementById('val-modal').classList.add('hidden');
});

// Keyboard close
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    document.getElementById('modal').classList.add('hidden');
    document.getElementById('val-modal').classList.add('hidden');
  }
});

// ── Init map marker at default coords ────────────────────────
updateMapMarker(-20.45, -54.60);
