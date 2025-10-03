// Nikola Runtime UI v1.3.3 — Refactored with proper artifact download

const FALLBACK_KEY = "super-secret-key-123";

// ---- Presets ----
const PRESETS = {
  medical: {
    name: 'Medical Radar',
    stack: 'react-static',
    pages: 'dashboard,patients,lab,pharmacy,settings'
  },
  engineering: {
    name: 'Site Manager',
    stack: 'react-static',
    pages: 'dashboard,boq,evm,qa-qc,hse,reports'
  },
  media: {
    name: 'Media Analyzer Lite',
    stack: 'fastapi',
    pages: 'dashboard,reports,settings'
  }
};

// ---- EVM Prefill ----
function setEVM() {
  const dataArea = document.getElementById('data');
  if (!dataArea) return;
  dataArea.value = JSON.stringify({ BAC: 100000, PV: 40000, EV: 35000, AC: 30000 }, null, 2);
  const kindSel = document.getElementById('kind');
  if (kindSel) kindSel.value = 'evm';
}

// ---- Send JSON to Nikola ----
async function send() {
  const kind = document.getElementById('kind')?.value;
  const key = document.getElementById('apiKey')?.value;
  const out = document.getElementById('out');

  let data;
  try {
    data = JSON.parse(document.getElementById('data').value);
  } catch {
    alert('JSON غير صالح في خانة البيانات');
    return;
  }

  try {
    const resp = await fetch('/api/nikola/build', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-API-KEY': key },
      body: JSON.stringify({ kind, data })
    });

    let payload;
    try { payload = await resp.json(); } catch { payload = null; }

    if (!resp.ok) {
      if (resp.status === 401) { explain401(out); return; }
      out.textContent = payload ? JSON.stringify(payload, null, 2) : `HTTP ${resp.status}: ${resp.statusText}`;
      return;
    }

    out.textContent = payload ? JSON.stringify(payload, null, 2) : 'Success';
  } catch (e) {
    out.textContent = 'Network error: ' + e.message;
  }
}

// ---- Download artifact with API key ----
async function downloadArtifact(url, filename) {
  const key = document.getElementById('b_apiKey').value;
  try {
    const resp = await fetch(url + '?ts=' + Date.now(), {
      headers: { 'X-API-KEY': key }
    });
    if (!resp.ok) {
      alert('Download failed: ' + resp.status);
      return;
    }
    const blob = await resp.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  } catch (e) {
    alert('Network error: ' + e.message);
  }
}

// ---- Build App ----
async function buildApp() {
  const key = document.getElementById('b_apiKey')?.value;
  const name = document.getElementById('b_name')?.value || 'Nikola-App';
  const stack = document.getElementById('b_stack')?.value;
  const pages = (document.getElementById('b_pages')?.value || '')
    .split(',')
    .map(s => s.trim())
    .filter(Boolean);

  const out = document.getElementById('b_out');

  try {
    const resp = await fetch('/api/nikola/build/app', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-API-KEY': key },
      body: JSON.stringify({ spec: { name, stack, pages } })
    });

    let payload;
    try { payload = await resp.json(); } catch { payload = null; }

    if (!resp.ok) {
      if (resp.status === 401) { explain401(out); return; }
      out.textContent = payload ? JSON.stringify(payload, null, 2) : `HTTP ${resp.status}: ${resp.statusText}`;
      return;
    }

    // Clear previous content
    out.innerHTML = JSON.stringify(payload, null, 2) + '\n\n';

    // Create download button that includes API key
    const fileUrl = payload.download;
    const filename = fileUrl.split('/').pop();
    const btn = document.createElement('button');
    btn.textContent = '⬇️ تحميل الحزمة المولَّدة';
    btn.addEventListener('click', () => downloadArtifact(fileUrl, filename));
    out.appendChild(btn);

  } catch (e) {
    out.textContent = 'Network error: ' + e.message;
  }
}

// ---- Apply Preset ----
function preset(kind) {
  const p = PRESETS[kind];
  if (!p) return;
  document.getElementById('b_name').value = p.name;
  document.getElementById('b_stack').value = p.stack;
  document.getElementById('b_pages').value = p.pages;
}

// ---- Autofill API key ----
async function autofillKey() {
  try {
    const res = await fetch('/api/key', { headers: { 'X-API-KEY': FALLBACK_KEY } });
    if (res.ok) {
      ['apiKey', 'b_apiKey'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = FALLBACK_KEY;
      });
      console.log('Autofilled API key.');
    }
  } catch (_) { }
}

// ---- Explain 401 ----
function explain401(target) {
  target.textContent = [
    "401 Unauthorized — المفتاح غير صحيح.",
    "الحل: اكتب المفتاح بالضبط في الحقلين:",
    FALLBACK_KEY
  ].join("\n");
}

// ---- Wire UI ----
document.addEventListener('DOMContentLoaded', async () => {
  const map = [
    ['btnSend', send],
    ['btnEvm', setEVM],
    ['btnBuild', buildApp],
    ['btnPresetMedical', () => preset('medical')],
    ['btnPresetEng', () => preset('engineering')],
    ['btnPresetMedia', () => preset('media')]
  ];
  map.forEach(([id, fn]) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('click', e => { e.preventDefault(); fn(); });
  });

  await autofillKey();
  console.log('Nikola Runtime UI v1.3.3 wired.');
});
