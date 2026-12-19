/* Insights page – patterns across all screened resumes */
(function () {
  const { esc } = HF;
  let data = null;
  const COMP = { skills: 'Skills match', semantic: 'Semantic similarity', experience: 'Experience', education: 'Education' };

  function hrows(items, color) {
    if (!items.length) return '<p class="note">Nothing to show yet.</p>';
    const max = Math.max(...items.map((i) => i.count), 1);
    return `<div class="hlist">${items.map((i) => `<div class="hrow"><span class="l" title="${esc(i.skill)}">${esc(i.skill)}</span>
      <div class="bar lg"><i class="${color}" data-w="${(i.count / max) * 100}" style="width:0"></i></div><span class="v">${i.count}</span></div>`).join('')}</div>`;
  }

  function render() {
    const main = document.getElementById('main');
    const head = `<section class="page-head"><div><h1 class="title">Insights</h1>
      <p class="sub">Patterns across all screened resumes for ${esc(HF.state.job.title || 'this role')}.</p></div></section>`;
    if (!data || !data.count) { main.innerHTML = head + HF.emptyCard(); HF.bindEmpty(main); return; }
    const d = data, maxH = Math.max(...d.histogram.map((h) => h.count), 1);
    const v = d.verdicts;
    main.innerHTML = head + `
      <section class="kpis enter">
        <div class="stat"><small>Average score</small><strong>${d.avg_score}</strong></div>
        <div class="stat"><small>Median score</small><strong>${d.median_score}</strong></div>
        <div class="stat"><small>Average experience</small><strong>${d.avg_years} yrs</strong></div>
        <div class="stat"><small>All must-haves found</small><strong>${d.all_musts} <span class="note">of ${d.count}</span></strong></div>
      </section>
      <section class="grid g-two-eq">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Score distribution</h2>
          <div class="hist">${d.histogram.map((h) => `<div class="col"><b>${h.count}</b><i data-h="${(h.count / maxH) * 100}" style="height:0"></i><span>${h.label}</span></div>`).join('')}</div></div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Verdicts</h2>
          <div class="donut-row">${HF.donut([{ value: v.strong, color: '#a3e635' }, { value: v.review, color: '#f5b53d' }, { value: v.low, color: '#fb7185' }])}
            <div class="donut-legend"><span><i style="background:#a3e635"></i>Strong match · ${v.strong}</span>
              <span><i style="background:#f5b53d"></i>Review · ${v.review}</span><span><i style="background:#fb7185"></i>Low match · ${v.low}</span></div></div>
          <p class="note">Labels are indicative groupings (70+ strong, 40–69 review, below 40 low). They are not hiring decisions.</p></div>
      </section>
      <section class="grid g-3eq">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Most common skill gaps</h2>${hrows(d.gaps, 'bg-bad')}</div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Most detected skills</h2>${hrows(d.top_skills.slice(0, 8), 'bg-good')}</div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Average score components</h2>
          <div class="hlist">${Object.keys(COMP).map((k) => `<div class="hrow"><span class="l">${COMP[k]}</span>
            <div class="bar lg"><i class="bg-good" data-w="${d.avg_components[k]}" style="width:0"></i></div><span class="v">${d.avg_components[k]}</span></div>`).join('')}</div></div>
      </section>
      <section class="grid g-two-eq">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Responsible use</h2>
          <ul class="checks" style="font-size:12px;line-height:1.6">
            <li><span class="ok">✓</span>Scores compare resumes with the criteria entered; they do not measure ability, performance or honesty.</li>
            <li><span class="ok">✓</span>Names, contact details and personal-attribute lines (age, gender…) are excluded from scoring.</li>
            <li><span class="ok">✓</span>Every score shows the evidence behind it; final decisions stay with human reviewers.</li>
            <li><span class="no">!</span>Masking identifiers does not prove the system is unbiased. Validate on real data and audit outcomes regularly.</li>
            ${d.low_confidence ? `<li><span class="no">!</span>${d.low_confidence} resume(s) have lower extraction confidence and need manual review.</li>` : ''}</ul></div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Data handling</h2>
          <p style="margin:0 0 8px">Original files are never saved. Only masked resume text and scores are kept in a local database on this machine (<b>${d.count}</b> record${d.count === 1 ? '' : 's'}).</p>
          <p class="note" style="margin:0 0 12px">Semantic engine: ${d.engine === 'sbert' ? 'Sentence-BERT' : 'TF-IDF cosine (offline fallback)'}</p>
          <div class="head-actions"><button class="btn btn-danger btn-sm" id="clearAll">Delete all candidate data</button>
            <button class="btn btn-sm" id="demoBtn">Reset to demo data</button></div></div>
      </section>`;
    HF.animate(main);
    document.getElementById('demoBtn').onclick = async () => { await HF.demo(); };
    document.getElementById('clearAll').onclick = async () => {
      if (!confirm('Delete all stored candidate data? This cannot be undone.')) return;
      try { HF.state = await HF.api('/api/candidates', { method: 'DELETE' }); HF.toast('All candidate data deleted', 'ok'); refresh(); }
      catch (e) { HF.toast(e.message, 'err'); }
    };
  }

  async function refresh() {
    try { data = await HF.api('/api/insights'); } catch (e) { HF.toast(e.message, 'err'); data = null; }
    render();
  }
  HF.boot(async () => { await refresh(); });
  // after demo/clear the state changes – re-fetch the aggregates
  const orig = HF.render;
  HF.render = () => { refresh(); };
})();
