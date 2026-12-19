/* Hireflow – shared helpers: API client, state, nav, charts, upload modal */
(function () {
  'use strict';
  const API_BASE = (location.protocol === 'file:' || ['5500', '5501', '3000'].includes(location.port))
    ? 'http://127.0.0.1:8000' : '';
  const PAGES = [['candidates', 'Candidates'], ['skills', 'Skills'], ['overview', 'Overview'],
                 ['analysis', 'Analysis'], ['insights', 'Insights']];
  const HF = (window.HF = {}); HF.apiBase = API_BASE;

  HF.esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const esc = HF.esc;
  HF.debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  /* ---------------- API ---------------- */
  HF.api = async (path, { method = 'GET', body, form } = {}) => {
    const opt = { method, headers: {} };
    if (form) opt.body = form;
    else if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    let res;
    try { res = await fetch(API_BASE + path, opt); }
    catch (e) { throw new Error('Cannot reach the Hireflow server. Start it with run.bat / run.sh and open http://127.0.0.1:8000'); }
    if (!res.ok) {
      let msg = res.statusText;
      try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail); } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  };

  /* ---------------- state ---------------- */
  HF.state = { job: null, candidates: [], stats: {}, engine: '' };
  HF.load = async () => { HF.state = await HF.api('/api/state'); return HF.state; };
  HF.reload = async () => { await HF.load(); if (HF.render) HF.render(); };
  HF.sorted = () => [...HF.state.candidates].sort((a, b) => b.result.score - a.result.score);
  HF.selectedId = () => {
    const id = Number(localStorage.getItem('hf_sel'));
    const hit = HF.state.candidates.find((c) => c.id === id);
    if (hit) return hit.id;
    const top = HF.sorted()[0];
    return top ? top.id : null;
  };
  HF.select = (id) => { try { localStorage.setItem('hf_sel', id); } catch (_) {} };
  HF.selected = () => HF.state.candidates.find((c) => c.id === HF.selectedId()) || null;
  HF.tone = (key) => (key === 'strong' ? 'good' : key === 'review' ? 'warn' : 'bad');
  HF.yrs = (y) => (y < 1 ? (y > 0 ? '<1 yr' : '0 yrs') : `${Math.round(y)} yr${Math.round(y) === 1 ? '' : 's'}`);
  HF.first = (n) => String(n).split(' ')[0];

  HF.saveJob = async (patch) => {
    const j = { ...HF.state.job, ...patch };
    HF.state = await HF.api('/api/job', { method: 'PUT', body: j });
    if (HF.render) HF.render();
  };
  HF.keepFocus = (fn) => {
    const a = document.activeElement;
    const id = a && a.id; const s = a && a.selectionStart; const e = a && a.selectionEnd;
    fn();
    if (id) { const n = document.getElementById(id); if (n) { n.focus(); try { n.setSelectionRange(s, e); } catch (_) {} } }
  };

  /* ---------------- UI bits ---------------- */
  HF.toast = (msg, tone = '') => {
    let box = document.querySelector('.toasts');
    if (!box) { box = document.createElement('div'); box.className = 'toasts'; document.body.appendChild(box); }
    const t = document.createElement('div');
    t.className = 'toast ' + tone; t.textContent = msg; box.appendChild(t);
    setTimeout(() => t.remove(), 4200);
  };

  HF.topbar = (active) => {
    document.getElementById('topbar').innerHTML = `
      <header class="topbar">
        <a class="brand" href="overview.html"><span class="brand-mark"></span><span>Hireflow</span></a>
        <nav class="nav" aria-label="Main">${PAGES.map(([k, l]) =>
          `<a href="${k}.html" class="${k === active ? 'on' : ''}" ${k === active ? 'aria-current="page"' : ''}>${l}</a>`).join('')}</nav>
      </header>`;
  };

  HF.highlight = (text, spans) => {
    let out = '', pos = 0;
    for (const s of spans) {
      if (s.start < pos) continue;
      out += esc(text.slice(pos, s.start)) +
        `<mark class="hl" title="${esc(s.skill)}">${esc(text.slice(s.start, s.end))}</mark>`;
      pos = s.end;
    }
    return out + esc(text.slice(pos));
  };

  HF.countUp = (el, to, ms = 800) => {
    if (!el) return;
    const t0 = performance.now();
    const step = (t) => {
      const p = Math.min(1, (t - t0) / ms);
      el.textContent = Math.round(to * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };

  /* ---------------- charts ---------------- */
  const TONE_COLORS = { good: ['#c9922a', '#a3e635'], warn: ['#b45309', '#f5b53d'], bad: ['#be123c', '#fb7185'] };
  HF.gauge = (score, tone = 'good') => {
    const R = 80, C = Math.PI * R;
    const [c1, c2] = TONE_COLORS[tone] || TONE_COLORS.good;
    let ticks = '';
    for (let i = 0; i <= 40; i++) {
      const a = Math.PI * (1 - i / 40), r1 = 92, r2 = i % 5 === 0 ? 101 : 96;
      ticks += `<line x1="${(110 + r1 * Math.cos(a)).toFixed(1)}" y1="${(110 - r1 * Math.sin(a)).toFixed(1)}" ` +
        `x2="${(110 + r2 * Math.cos(a)).toFixed(1)}" y2="${(110 - r2 * Math.sin(a)).toFixed(1)}" stroke="rgba(255,255,255,.2)" stroke-width="1.2"/>`;
    }
    return `<svg viewBox="0 0 220 126" class="gauge" role="img" aria-label="Score ${score} out of 100">
      <defs><linearGradient id="gg" x1="30" y1="0" x2="190" y2="0" gradientUnits="userSpaceOnUse">
        <stop offset="0" stop-color="${c1}"/><stop offset="1" stop-color="${c2}"/></linearGradient></defs>
      ${ticks}
      <path d="M30 110 A80 80 0 0 1 190 110" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="12" stroke-linecap="round"/>
      <path class="gauge-arc" d="M30 110 A80 80 0 0 1 190 110" fill="none" stroke="url(#gg)" stroke-width="12"
        stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}" data-target="${C * (1 - score / 100)}"/>
      <text x="110" y="104" text-anchor="middle" class="gauge-num" data-count="${score}">0</text></svg>`;
  };
  HF.animate = (root) => {
    requestAnimationFrame(() => requestAnimationFrame(() => {
      root.querySelectorAll('.gauge-arc').forEach((p) => { p.style.strokeDashoffset = p.dataset.target; });
      root.querySelectorAll('[data-count]').forEach((n) => HF.countUp(n, Number(n.dataset.count)));
      root.querySelectorAll('.bar > i[data-w]').forEach((b) => { b.style.width = b.dataset.w + '%'; });
      root.querySelectorAll('.hist i[data-h]').forEach((b) => { b.style.height = b.dataset.h + '%'; });
    }));
  };

  HF.lineChart = (el, pts, selId) => {
    if (!el) return;
    const w = el.clientWidth || 420, h = 190, pl = 30, pr = 26, pt = 16, pb = 30;
    const n = pts.length;
    const x = (i) => (n === 1 ? w / 2 : pl + (i * (w - pl - pr)) / (n - 1));
    const y = (v) => pt + (1 - v / 100) * (h - pt - pb);
    let g = '';
    [0, 50, 100].forEach((v) => {
      g += `<line x1="${pl}" x2="${w - pr}" y1="${y(v)}" y2="${y(v)}" stroke="rgba(255,255,255,.06)"/>` +
           `<text x="${pl - 8}" y="${y(v) + 3}" text-anchor="end" font-size="9" fill="#5d7384">${v}</text>`;
    });
    const path = pts.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ');
    const dots = pts.map((p, i) => {
      const on = p.id === selId;
      return `<circle cx="${x(i)}" cy="${y(p.value)}" r="${on ? 6 : 4}" fill="${on ? '#fff' : '#22d3ee'}" ` +
        `${on ? 'stroke="rgba(34,211,238,.5)" stroke-width="4"' : ''}><title>${esc(p.name)}: ${p.value}</title></circle>` +
        `<text x="${x(i)}" y="${h - 9}" text-anchor="middle" font-size="10" fill="${on ? '#e8f2f9' : '#6f8696'}">${esc(HF.first(p.name))}</text>`;
    }).join('');
    el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" height="${h}" role="img" aria-label="Score by candidate">${g}
      <path d="${path}" fill="none" stroke="#22b8cf" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>${dots}</svg>`;
  };

  HF.donut = (segments) => {
    const total = segments.reduce((a, s) => a + s.value, 0);
    const R = 40, C = 2 * Math.PI * R;
    let off = 0, arcs = '';
    if (total) segments.forEach((s) => {
      const len = (s.value / total) * C;
      arcs += `<circle cx="60" cy="60" r="${R}" fill="none" stroke="${s.color}" stroke-width="14" ` +
        `stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-off}" transform="rotate(-90 60 60)"/>`;
      off += len;
    });
    return `<svg viewBox="0 0 120 120" width="120" height="120" role="img" aria-label="Verdict distribution">
      <circle cx="60" cy="60" r="${R}" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="14"/>${arcs}
      <text x="60" y="58" text-anchor="middle" font-size="22" font-weight="800" fill="#fff" font-family="inherit">${total}</text>
      <text x="60" y="73" text-anchor="middle" font-size="9" fill="#8aa0b1" font-family="inherit">screened</text></svg>`;
  };

  /* ---------------- upload modal ---------------- */
  HF.openUpload = (onClose) => {
    const ov = document.createElement('div');
    ov.className = 'overlay';
    ov.innerHTML = `
      <div class="modal" role="dialog" aria-modal="true" aria-labelledby="upTitle">
        <h3 id="upTitle">Upload a resume</h3>
        <div class="row"><label class="f" for="upName">Candidate name</label>
          <input id="upName" class="in" placeholder="e.g. Rushika Londhe" maxlength="80"></div>
        <div class="row"><label class="f" for="upText">Resume text</label>
          <textarea id="upText" class="in" rows="6" placeholder="Paste resume text"></textarea></div>
        <div class="row"><div class="drop" id="upDrop" tabindex="0">Or drop PDF / DOCX / TXT files here (or click to browse). Select several files to compare multiple resumes.</div>
          <input id="upFile" type="file" accept=".pdf,.docx,.txt" multiple hidden>
          <ul class="filelist" id="upList"></ul></div>
        <p class="note">Names, emails, phone numbers and links are masked before scoring. Original files are never saved.</p>
        <div class="err" id="upErr" role="alert"></div>
        <div class="modal-actions"><button class="btn" id="upCancel">Cancel</button>
          <button class="btn btn-primary" id="upGo">Score resume</button></div>
      </div>`;
    document.body.appendChild(ov);
    const $ = (id) => ov.querySelector('#' + id);
    let files = [];
    const close = () => { ov.remove(); document.removeEventListener('keydown', onKey); if (onClose) onClose(); };
    const onKey = (e) => { if (e.key === 'Escape') close(); };
    document.addEventListener('keydown', onKey);
    ov.addEventListener('mousedown', (e) => { if (e.target === ov) close(); });
    const draw = () => {
      $('upList').innerHTML = files.map((f, i) =>
        `<li><span>${esc(f.name)}</span><button data-i="${i}" aria-label="Remove file">×</button></li>`).join('');
      $('upList').querySelectorAll('button').forEach((b) => b.onclick = () => { files.splice(Number(b.dataset.i), 1); draw(); });
    };
    const add = (list) => { files = files.concat([...list]); draw(); };
    $('upDrop').onclick = () => $('upFile').click();
    $('upDrop').onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); $('upFile').click(); } };
    $('upFile').onchange = (e) => { add(e.target.files); e.target.value = ''; };
    ['dragenter', 'dragover'].forEach((ev) => $('upDrop').addEventListener(ev, (e) => { e.preventDefault(); $('upDrop').classList.add('over'); }));
    ['dragleave', 'drop'].forEach((ev) => $('upDrop').addEventListener(ev, (e) => { e.preventDefault(); $('upDrop').classList.remove('over'); }));
    $('upDrop').addEventListener('drop', (e) => add(e.dataTransfer.files));
    $('upCancel').onclick = close;
    $('upGo').onclick = async () => {
      const name = $('upName').value.trim(), text = $('upText').value.trim();
      $('upErr').textContent = '';
      if (!files.length && text.length < 30) { $('upErr').textContent = 'Paste the resume text or choose at least one file.'; return; }
      $('upGo').disabled = true; $('upGo').textContent = 'Scoring…';
      const errors = []; let ok = 0;
      const send = async (fd, label) => {
        try { await HF.api('/api/candidates', { method: 'POST', form: fd }); ok++; }
        catch (e) { errors.push(`${label}: ${e.message}`); }
      };
      if (files.length) {
        for (const f of files) {
          const fd = new FormData(); fd.append('file', f);
          fd.append('name', files.length === 1 ? name : '');
          await send(fd, f.name);
        }
      } else {
        const fd = new FormData(); fd.append('name', name); fd.append('text', text);
        await send(fd, 'Resume');
      }
      await HF.load();
      if (ok) HF.toast(`${ok} resume${ok > 1 ? 's' : ''} scored`, 'ok');
      if (errors.length) {
        $('upErr').textContent = errors.join('\n');
        $('upGo').disabled = false; $('upGo').textContent = 'Score resume';
        files = []; draw();
        if (HF.render) HF.render();
        if (!ok) return;
        return;
      }
      close();
      if (HF.render) HF.render();
    };
    setTimeout(() => $('upName').focus(), 30);
  };

  HF.demo = async () => {
    if (HF.state.candidates.length && !confirm('Replace current data with the demo candidates?')) return;
    HF.state = await HF.api('/api/demo', { method: 'POST' });
    HF.toast('Demo data loaded', 'ok');
    if (HF.render) HF.render();
  };

  HF.emptyCard = (msg) => `<div class="card empty"><h3>No candidates yet</h3><p>${esc(msg || 'Upload a resume to see scores, evidence and insights.')}</p>
    <div class="head-actions"><button class="btn btn-primary" data-act="upload">Upload resume</button>
    <button class="btn" data-act="demo">Load demo data</button></div></div>`;
  HF.bindEmpty = (root) => {
    root.querySelectorAll('[data-act="upload"]').forEach((b) => b.onclick = () => HF.openUpload());
    root.querySelectorAll('[data-act="demo"]').forEach((b) => b.onclick = HF.demo);
  };

  /* ---------------- boot ---------------- */
  HF.boot = async (render) => {
    HF.topbar(document.body.dataset.page);
    HF.render = () => HF.keepFocus(render);
    try { await HF.load(); }
    catch (e) {
      document.getElementById('main').innerHTML = `<div class="card empty"><h3>Server not reachable</h3><p>${esc(e.message)}</p></div>`;
      return;
    }
    render();
    window.addEventListener('resize', HF.debounce(() => HF.render && HF.render(), 200));
  };
})();
