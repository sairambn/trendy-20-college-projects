const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const shortHash = (h) => h ? `${h.slice(0, 12)}…${h.slice(-8)}` : '—';
let toastTimer;
function toast(msg) { const el = document.getElementById('toast'); el.textContent = msg; el.classList.remove('hidden'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.add('hidden'), 3200); }
async function api(url, opts) { const r = await fetch(url, opts); const d = await r.json(); if (!r.ok) throw new Error(d.error || 'Request failed'); return d; }

document.querySelectorAll('.tab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
    if (btn.dataset.tab === 'explorer') loadChain();
  });
});

function renderQrSvg(matrix) {
  const n = matrix.length, cell = 8, size = n * cell;
  let rects = '';
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (matrix[r][c]) rects += `<rect x="${c*cell}" y="${r*cell}" width="${cell}" height="${cell}" fill="#0F172A"/>`;
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" xmlns="http://www.w3.org/2000/svg">${rects}</svg>`;
}

async function loadDashboard() {
  const d = await api('/api/dashboard');
  document.getElementById('kpiBlocks').textContent = d.total_blocks;
  document.getElementById('kpiCerts').textContent = d.total_certificates;
  document.getElementById('kpiIntegrity').textContent = d.chain_valid ? '100% VALID' : `${d.issue_count} TAMPERED`;
  document.getElementById('kpiMineMs').textContent = `${d.avg_mine_ms} ms`;
  const badge = document.getElementById('chainBadge');
  badge.textContent = d.chain_valid ? 'Ledger Verified ✓' : `TAMPER ALERT (${d.issue_count})`;
  badge.className = 'badge ' + (d.chain_valid ? 'ok' : 'bad');

  document.getElementById('certTableBody').innerHTML = d.certificates.map((c) => `
    <tr>
      <td><code>${esc(c.cert_id)}</code></td>
      <td>#${c.block_index}</td>
      <td>${esc(c.student_name)}<br><small class="muted">${esc(c.roll_number)}</small></td>
      <td>${esc(c.degree)} · ${esc(c.department)}</td>
      <td><strong>${Number(c.cgpa).toFixed(2)}</strong></td>
      <td class="mono">${esc(shortHash(c.cert_hash))}</td>
      <td><span class="badge ${c.revoked ? 'bad' : 'ok'}">${c.revoked ? 'REVOKED' : 'ACTIVE'}</span></td>
    </tr>`).join('');

  document.getElementById('logList').innerHTML = (d.recent_logs.length ? d.recent_logs : []).map((l) => `
    <li><span><code>${esc(l.cert_id)}</code> — <strong>${esc(l.result)}</strong></span><span class="muted">${esc(l.checked_at)}</span></li>`).join('') || '<li class="muted">No verification audits yet.</li>';

  const sel = document.getElementById('tamperSelect');
  sel.innerHTML = d.certificates.map((c) => `<option value="${esc(c.cert_id)}">${esc(c.cert_id)} — ${esc(c.student_name)} (CGPA ${c.cgpa})</option>`).join('');
}

async function loadChain() {
  const data = await api('/api/chain');
  document.getElementById('chainContainer').innerHTML = data.blocks.map((b) => `
    <div class="block-card ${b.valid ? '' : 'invalid'}">
      <div class="block-head"><strong>Block #${b.block_index} ${b.block_index === 0 ? '(GENESIS)' : ''}</strong><span class="badge ${b.valid ? 'ok' : 'bad'}">${b.valid ? 'VALID PoW' : 'INVALID / TAMPERED'}</span></div>
      <div class="block-kv">
        <span class="muted">Block Hash</span><code class="mono">${esc(b.block_hash)}</code>
        <span class="muted">Prev Hash</span><code class="mono">${esc(b.prev_hash)}</code>
        <span class="muted">Merkle Root</span><code class="mono">${esc(b.merkle_root)}</code>
        <span class="muted">Nonce / Diff</span><span>${b.nonce} / ${b.difficulty} leading zeros (${b.mine_ms} ms)</span>
        <span class="muted">Certificates</span><span>${b.certs.length ? b.certs.map((c) => esc(c.cert_id)).join(', ') : 'Genesis (none)'}</span>
      </div>
      ${b.issues.length ? `<div class="result-box" style="border-color:#EF4444;color:#FCA5A5">${b.issues.map(esc).join('<br>')}</div>` : ''}
    </div>`).join('');
}

async function verifyCert() {
  const cid = document.getElementById('verifyInput').value.trim();
  if (!cid) return;
  const [res, qr] = await Promise.all([api(`/api/verify/${encodeURIComponent(cid)}`), api(`/api/qr/${encodeURIComponent(cid)}`)]);
  const box = document.getElementById('verifyResult');
  if (!res.found) {
    box.innerHTML = `<div class="result-box" style="border-color:#EF4444"><strong>NOT FOUND</strong>: No record for <code>${esc(cid)}</code> on chain.</div>`;
    return;
  }
  const c = res.certificate;
  box.innerHTML = `
    <div class="cert-pass">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
        <h4 style="margin:0">${esc(c.institution)}</h4>
        <span class="badge ${res.valid ? 'ok' : 'bad'}">${esc(res.status)}</span>
      </div>
      <p style="font-size:1.15rem;margin:6px 0"><strong>${esc(c.student_name)}</strong> (${esc(c.roll_number)})</p>
      <p class="muted">${esc(c.degree)} in ${esc(c.department)} · CGPA <strong>${Number(c.cgpa).toFixed(2)}</strong> · Issued ${esc(c.issue_date)}</p>
      <div class="block-kv">
        <span class="muted">Block</span><span>#${c.block_index}</span>
        <span class="muted">Stored Leaf</span><code class="mono">${esc(shortHash(c.cert_hash))}</code>
        <span class="muted">Recomputed</span><code class="mono">${esc(shortHash(res.recomputed_hash))}</code>
      </div>
      ${res.issues.length ? `<p style="color:#FCA5A5;font-size:.84rem">${res.issues.map(esc).join(' | ')}</p>` : ''}
    </div>
    <div style="text-align:center"><div class="qr-wrap">${renderQrSvg(qr.matrix)}</div><p class="muted" style="margin-top:8px"><code>${esc(c.cert_id)}</code></p></div>`;
  loadDashboard();
}

document.getElementById('verifyBtn').addEventListener('click', verifyCert);
document.getElementById('issueForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const payload = Object.fromEntries(new FormData(e.target).entries());
  try {
    const res = await api('/api/issue', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const box = document.getElementById('issueResult');
    box.classList.remove('hidden');
    box.innerHTML = `<strong>Mined Block #${res.block.block_index}</strong> in <b>${res.block.mine_ms} ms</b> (nonce ${res.block.nonce})<br>Cert ID: <code>${esc(res.certificate.cert_id)}</code><br>Block Hash: <code class="mono">${esc(res.block.block_hash)}</code>`;
    toast(`Certificate ${res.certificate.cert_id} anchored on Block #${res.block.block_index}!`);
    loadDashboard(); loadChain();
  } catch (err) { toast(err.message); }
});

document.getElementById('tamperBtn').addEventListener('click', async () => {
  const cid = document.getElementById('tamperSelect').value;
  const cgpa = parseFloat(document.getElementById('tamperCgpa').value);
  const res = await api('/api/tamper', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cert_id: cid, cgpa }) });
  const box = document.getElementById('tamperResult');
  box.classList.remove('hidden');
  box.innerHTML = `<strong>Result: <span style="color:#F87171">${esc(res.status)}</span></strong><br>Stored Hash: <code class="mono">${esc(shortHash(res.certificate.cert_hash))}</code><br>Recomputed: <code class="mono">${esc(shortHash(res.recomputed_hash))}</code><br>${res.issues.map(esc).join('<br>')}`;
  toast('Tamper detected! Chain integrity alert triggered.');
  loadDashboard();
});

document.getElementById('repairBtn').addEventListener('click', async () => {
  const cid = document.getElementById('tamperSelect').value;
  const res = await api('/api/repair', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cert_id: cid }) });
  const box = document.getElementById('tamperResult');
  box.classList.remove('hidden');
  box.innerHTML = `<strong>Restored: <span style="color:#34D399">${esc(res.status)}</span></strong> · Chain Valid: <b>${res.chain_valid}</b>`;
  toast('Authentic seed record restored!');
  loadDashboard();
});

loadDashboard().then(verifyCert).catch((err) => toast(err.message));
