/* Overview page – scan, score and shortlist candidates against the role */
(function () {
  const { esc } = HF;
  let first = true;

  function render() {
    const { job, stats } = HF.state;
    const list = HF.sorted(), sel = HF.selected();
    const r = sel && sel.result;
    const main = document.getElementById('main');

    const header = `
      <section class="page-head">
        <div><h1 class="title">Resume Screener and ATS Scorer</h1>
          <p class="sub">Scan, score and compare candidates against your role.</p></div>
        <div class="seg" role="group" aria-label="Actions">
          <button id="btnScan" class="on">Start scan</button><button id="btnUpload">Upload data</button></div>
      </section>
      <section class="jobform">
        <div class="fld"><label class="f" for="jobTitle">Job title</label>
          <input id="jobTitle" class="in" value="${esc(job.title)}"></div>
        <div class="fld grow"><label class="f" for="jobSkills">Must-have skills (comma separated)</label>
          <input id="jobSkills" class="in" value="${esc(job.must_have.join(', '))}"></div>
        <div class="fld sm"><label class="f" for="jobYears">Min. years</label>
          <input id="jobYears" class="in" type="number" min="0" max="40" step="0.5" value="${esc(job.min_years)}"></div>
      </section>`;

    let body;
    if (!list.length) {
      body = HF.emptyCard('Upload a resume or load the demo candidates to see the dashboard.');
    } else {
      const chips = list.map((c) => `<button class="chip ${c.id === sel.id ? 'on' : ''}" data-id="${c.id}">${esc(c.name)}
        <b class="s-${HF.tone(c.result.verdict_key)}">${c.result.score}</b></button>`).join('');
      const tone = HF.tone(r.verdict_key);
      const miss = r.skills_total - r.skills_matched;
      const bar = r.keyword_pct;
      body = `
      <div class="chips">${chips}</div>
      <section class="grid g-top ${first ? 'enter' : ''}">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Today's overview</h2>
          <div class="mini">
            <div><small>Screened</small><strong>${stats.screened}</strong></div>
            <div><small>Strong match</small><strong>${stats.strong}</strong></div>
            <div><small>Avg score</small><strong>${stats.avg_score}</strong></div>
            <div><small>Top score</small><strong>${stats.top_score}</strong></div></div>
          <button class="btn btn-primary btn-block" id="openTop">Open top match</button></div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>ATS score</h2>
          <div class="gauge-wrap" id="gaugeBox">${HF.gauge(r.score, tone)}
            <span class="badge ${tone}">${esc(r.verdict)}</span>
            <p class="note">Indicative score – not a hiring decision</p></div></div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Score by candidate
            <span class="right">${esc(sel.name)}: ${r.score}</span></h2>
          <div class="chart" id="lineBox"></div></div>
      </section>
      <section class="grid g-bottom ${first ? 'enter' : ''}">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Live resume scan
            <span class="right">${r.skills_matched} of ${r.skills_total} skills found</span></h2>
          <div class="scanbox" id="scanBox">${HF.highlight(r.display_text, r.spans)}</div>
          <p class="note">Names and contact details are masked and not used for scoring.</p></div>
        <div class="stack">
          <div class="card"><h2 class="card-title"><span class="dot"></span>Keyword match</h2>
            <div class="big-pct s-${tone}">${bar}%</div>
            <div class="bar lg" style="margin-top:8px"><i class="bg-${tone}" data-w="${bar}" style="width:0"></i></div>
            <p class="note">${miss ? `${miss} required skill${miss > 1 ? 's' : ''} not found` : 'All required skills found'}</p></div>
          <div class="card"><h2 class="card-title"><span class="dot"></span>Format health
              <span class="right">${r.format.score}%</span></h2>
            <ul class="checks">${r.format.checks.map((c) =>
              `<li><span class="${c.ok ? 'ok' : 'no'}">${c.ok ? '✓' : '!'}</span>${esc(c.label)}</li>`).join('')}</ul></div>
        </div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>AI suggestions</h2>
          <div class="sugg">${r.suggestions.slice(0, 5).map((s) =>
            `<div class="sugg-item ${s.tone}"><b>${esc(s.title)}</b><span>${esc(s.detail)}</span></div>`).join('')}</div>
          ${r.warnings.length ? `<p class="note">⚠ ${esc(r.warnings[0])}</p>` : ''}</div>
      </section>`;
    }

    HF.keepFocus(() => { main.innerHTML = header + body; });
    bind(list, sel);
    HF.animate(main);
    if (list.length) HF.lineChart(document.getElementById('lineBox'),
      list.map((c) => ({ id: c.id, name: c.name, value: c.result.score })), sel.id);
    first = false;
  }

  function bind(list, sel) {
    const save = HF.debounce(async () => {
      try {
        await HF.saveJob({
          title: document.getElementById('jobTitle').value,
          must_have: document.getElementById('jobSkills').value,
          min_years: Number(document.getElementById('jobYears').value) || 0,
        });
      } catch (e) { HF.toast(e.message, 'err'); }
    }, 700);
    ['jobTitle', 'jobSkills', 'jobYears'].forEach((id) => document.getElementById(id).addEventListener('input', save));
    document.querySelectorAll('.chip').forEach((b) => b.onclick = () => { HF.select(Number(b.dataset.id)); render(); });
    HF.bindEmpty(document.getElementById('main'));
    document.getElementById('btnUpload').onclick = () => HF.openUpload();
    document.getElementById('btnScan').onclick = async () => {
      const box = document.getElementById('scanBox');
      if (box) { box.classList.remove('scanning'); void box.offsetWidth; box.classList.add('scanning'); }
      try { HF.state = await HF.api('/api/rescore', { method: 'POST' }); } catch (e) { HF.toast(e.message, 'err'); return; }
      setTimeout(render, 1500);
    };
    const top = document.getElementById('openTop');
    if (top) top.onclick = () => { HF.select(list[0].id); location.href = 'analysis.html'; };
  }

  HF.boot(render);
})();
