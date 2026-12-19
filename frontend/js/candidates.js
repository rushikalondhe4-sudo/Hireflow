/* Candidates page – role requirements and ranked list */
(function () {
  const { esc } = HF;
  const ui = { q: '', verdict: 'all' };
  const EDU = [['any', 'Any'], ['diploma', 'Diploma'], ['bachelor', "Bachelor's"], ['master', "Master's"]];

  function render() {
    const { job, stats } = HF.state;
    const all = HF.sorted();
    const rows = all.filter((c) => c.name.toLowerCase().includes(ui.q.toLowerCase()) &&
      (ui.verdict === 'all' || c.result.verdict_key === ui.verdict));
    const main = document.getElementById('main');

    const tbody = rows.map((c) => {
      const r = c.result, t = HF.tone(r.verdict_key), rank = all.indexOf(c) + 1;
      return `<tr class="click" data-id="${c.id}">
        <td>${rank}</td><td><b>${esc(c.name)}</b>${r.confidence !== 'high' ? ' <span class="badge warn" title="Check extraction manually">check</span>' : ''}</td>
        <td>${r.skills_matched}/${r.skills_total}</td><td>${HF.yrs(r.years)}</td>
        <td><div class="num s-${t}">${r.score}</div><div class="bar"><i class="bg-${t}" style="width:${r.score}%"></i></div></td>
        <td class="s-${t}">${esc(r.verdict)}</td>
        <td><button class="ghost-btn" data-del="${c.id}" aria-label="Remove ${esc(c.name)}">Remove</button></td></tr>`;
    }).join('');

    main.innerHTML = `
      <section class="page-head">
        <div><h1 class="title">Candidates</h1><p class="sub">Set your requirements and review ranked candidates.</p></div>
        <div class="head-actions">
          <button class="btn btn-sm" id="exportCsv"${all.length ? '' : ' disabled'}>Export CSV</button>
          <button class="btn btn-primary" id="uploadBtn">Upload resume</button></div>
      </section>
      <section class="stats">
        <div class="stat"><small>Screened</small><strong>${stats.screened}</strong></div>
        <div class="stat"><small>Strong match</small><strong class="s-good">${stats.strong}</strong></div>
        <div class="stat"><small>Review</small><strong class="s-warn">${stats.review}</strong></div>
        <div class="stat"><small>Low match</small><strong class="s-bad">${stats.low}</strong></div>
        <div class="stat"><small>Avg score</small><strong>${stats.avg_score}</strong></div>
      </section>
      <section class="grid g-two">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Role requirements <span class="right" id="saved"></span></h2>
          <div class="row" style="margin-bottom:10px"><label class="f" for="jTitle">Job title</label>
            <input id="jTitle" class="in" value="${esc(job.title)}"></div>
          <div style="margin-bottom:10px"><label class="f" for="jSkills">Must-have skills (comma separated)</label>
            <textarea id="jSkills" class="in" rows="3">${esc(job.must_have.join(', '))}</textarea></div>
          <div style="display:flex;gap:10px;margin-bottom:10px">
            <div style="flex:1"><label class="f" for="jYears">Minimum years of experience</label>
              <input id="jYears" class="in" type="number" min="0" max="40" step="0.5" value="${esc(job.min_years)}"></div>
            <div style="flex:1"><label class="f" for="jEdu">Education</label>
              <select id="jEdu" class="in">${EDU.map(([v, l]) => `<option value="${v}" ${job.education === v ? 'selected' : ''}>${l}</option>`).join('')}</select></div></div>
          <div style="margin-bottom:10px"><label class="f" for="jPref">Nice-to-have skills (optional)</label>
            <input id="jPref" class="in" value="${esc(job.preferred.join(', '))}"></div>
          <div><label class="f" for="jDesc">Job description (optional, improves semantic comparison)</label>
            <textarea id="jDesc" class="in" rows="4" placeholder="Paste the job description here">${esc(job.jd_text)}</textarea></div>
          <p class="note">Must-have skills count fully; nice-to-have skills count half. Leave must-haves empty to extract them from the job description.</p></div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Ranked candidates
            <span class="right">${rows.length} of ${all.length}</span></h2>
          <div class="tbl-tools">
            <input id="q" class="in" placeholder="Search by name" aria-label="Search by name" value="${esc(ui.q)}">
            <select id="vf" class="in" aria-label="Filter by verdict">
              <option value="all">All verdicts</option><option value="strong">Strong match</option>
              <option value="review">Review</option><option value="low">Low match</option></select></div>
          ${all.length ? `<div class="scroll-x"><table class="tbl"><thead><tr><th>#</th><th>Name</th><th>Skills</th><th>Experience</th>
              <th>Score</th><th>Verdict</th><th></th></tr></thead><tbody>${tbody ||
              '<tr><td colspan="7" class="center note">No candidates match the filter.</td></tr>'}</tbody></table></div>
            <p class="note">Scores are indicative. Final screening decisions stay with human reviewers.</p>` : HF.emptyCard()}
        </div>
      </section>`;
    document.getElementById('vf').value = ui.verdict;
    bind(all);
  }

  function bind(all) {
    const main = document.getElementById('main');
    const saved = document.getElementById('saved');
    const save = HF.debounce(async () => {
      try {
        await HF.saveJob({
          title: document.getElementById('jTitle').value,
          must_have: document.getElementById('jSkills').value,
          min_years: Number(document.getElementById('jYears').value) || 0,
          education: document.getElementById('jEdu').value,
          preferred: document.getElementById('jPref').value,
          jd_text: document.getElementById('jDesc').value,
        });
        const s = document.getElementById('saved'); if (s) s.textContent = 'Saved ✓';
      } catch (e) { HF.toast(e.message, 'err'); }
    }, 700);
    ['jTitle', 'jSkills', 'jYears', 'jEdu', 'jPref', 'jDesc'].forEach((id) => {
      const el = document.getElementById(id);
      el.addEventListener('input', () => { saved.textContent = 'Saving…'; save(); });
      el.addEventListener('change', () => { saved.textContent = 'Saving…'; save(); });
    });
    document.getElementById('q').addEventListener('input', (e) => { ui.q = e.target.value; HF.keepFocus(render); });
    document.getElementById('vf').addEventListener('change', (e) => { ui.verdict = e.target.value; render(); });
    document.getElementById('uploadBtn').onclick = () => HF.openUpload();
    HF.bindEmpty(main);
    main.querySelectorAll('tr.click').forEach((tr) => tr.onclick = () => {
      HF.select(Number(tr.dataset.id)); location.href = 'analysis.html';
    });
    main.querySelectorAll('[data-del]').forEach((b) => b.onclick = async (e) => {
      e.stopPropagation();
      const c = all.find((x) => x.id === Number(b.dataset.del));
      if (!confirm(`Remove ${c.name} and their stored data?`)) return;
      try { HF.state = await HF.api(`/api/candidates/${c.id}`, { method: 'DELETE' }); HF.toast('Candidate removed', 'ok'); render(); }
      catch (err) { HF.toast(err.message, 'err'); }
    });
    const ex = document.getElementById('exportCsv');
    if (ex) ex.onclick = () => {
      const q = (v) => `"${String(v).replace(/"/g, '""')}"`;
      const lines = [['Rank', 'Name', 'Score', 'Verdict', 'Skills matched', 'Skills required', 'Years', 'Missing skills'].join(',')];
      all.forEach((c, i) => {
        const r = c.result;
        lines.push([i + 1, q(c.name), r.score, q(r.verdict), r.skills_matched, r.skills_total, r.years,
          q(r.requirements.filter((x) => x.status === 'missing').map((x) => x.skill).join('; '))].join(','));
      });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/csv' }));
      a.download = 'hireflow-ranking.csv'; a.click(); URL.revokeObjectURL(a.href);
    };
  }

  HF.boot(render);
})();
