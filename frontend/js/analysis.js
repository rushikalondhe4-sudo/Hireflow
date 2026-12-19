/* Analysis page – how one candidate's score was built, with evidence */
(function () {
  const { esc } = HF;
  const LABELS = { skills: 'Skills match', semantic: 'Semantic similarity', experience: 'Experience', education: 'Education' };
  const HELP = {
    skills: 'Must-have skills found (direct, or via a tool that implies them). Related skills earn half credit.',
    semantic: 'Text similarity between the resume and the job description or requirements.',
    experience: 'Years found in the resume compared with the minimum years requested.',
    education: 'Highest qualification detected compared with the education requirement.',
  };
  let mode = localStorage.getItem('hf_mode') || 'recruiter';

  function evidence(it) {
    if (it.status === 'missing') return '<span class="kind">Not found in resume text</span>';
    let snip = esc(it.evidence);
    if (it.matched_text) {
      const re = new RegExp(esc(it.matched_text).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'i');
      snip = snip.replace(re, (m) => `<mark class="ev">${m}</mark>`);
    }
    const via = it.via ? `<div class="kind">${it.status === 'related' ? 'related skill: ' : 'via '}${esc(it.via)}</div>` : '';
    return `<div class="evid">${snip}</div>${via}`;
  }

  function render() {
    const main = document.getElementById('main');
    const list = HF.sorted(), c = HF.selected();
    const head = `<section class="page-head"><div><h1 class="title">Analysis</h1>
      <p class="sub">See exactly how a candidate's indicative score was built, with evidence from the resume.</p></div>
      <div class="seg" role="group" aria-label="View"><button id="mRec" class="${mode === 'recruiter' ? 'on' : ''}">Recruiter view</button>
      <button id="mCand" class="${mode === 'candidate' ? 'on' : ''}">Candidate feedback</button></div></section>`;
    if (!c) { main.innerHTML = head + HF.emptyCard(); HF.bindEmpty(main); bindMode(); return; }

    const r = c.result, tone = HF.tone(r.verdict_key);
    const chips = list.map((x) => `<button class="chip ${x.id === c.id ? 'on' : ''}" data-id="${x.id}">${esc(x.name)}
      <b class="s-${HF.tone(x.result.verdict_key)}">${x.result.score}</b></button>`).join('');
    const banners = r.warnings.map((w) => `<div class="banner">⚠ ${esc(w)}</div>`).join('') +
      (r.confidence !== 'high' ? '<div class="banner">Extraction confidence is ' + esc(r.confidence) + '. Please review the resume manually.</div>' : '') +
      (r.auto_requirements ? '<div class="banner info">Must-have skills were extracted automatically from the job description.</div>' : '');

    const comps = Object.keys(LABELS).map((k) => {
      const v = r.components[k], w = r.weights[k], pts = (v * w).toFixed(1);
      const t = v >= 70 ? 'good' : v >= 40 ? 'warn' : 'bad';
      return `<div class="comp" title="${esc(HELP[k])}"><div class="top"><b>${LABELS[k]}</b><span>${v}% × ${Math.round(w * 100)}% weight = <b class="s-${t}">${pts}</b> pts</span></div>
        <div class="bar lg"><i class="bg-${t}" data-w="${v}" style="width:0"></i></div></div>`;
    }).join('');

    const rows = r.requirements.map((it) => `<tr><td><b>${esc(it.skill)}</b><div class="kind">${it.kind === 'must' ? 'must-have' : 'nice-to-have'}</div></td>
      <td><span class="status ${it.status}">${it.status === 'matched' ? 'Matched' : it.status === 'related' ? 'Related' : 'Missing'}</span></td>
      <td>${evidence(it)}</td></tr>`).join('');

    const yd = r.years_detail;
    const details = `<ul class="checks" style="font-size:12px">
      <li><b>Experience:</b> ${r.years} yrs <span class="kind">(${esc(yd.source)}${yd.stated && yd.from_dates ? `; dates ${yd.from_dates}, stated ${yd.stated}` : ''})</span></li>
      <li><b>Education detected:</b> ${esc(r.education_level)}</li>
      <li><b>Sections found:</b> ${r.sections.length ? esc(r.sections.join(', ')) : 'none'}</li>
      <li><b>Words:</b> ${r.word_count} · <b>Semantic engine:</b> ${esc(r.engine === 'sbert' ? 'Sentence-BERT' : 'TF-IDF cosine')}</li></ul>
      <div style="margin-top:8px">${r.skills_found.slice(0, 30).map((s) => `<span class="tag hit">${esc(s)}</span>`).join('') || '<span class="note">No known skills detected.</span>'}</div>`;

    let lower;
    if (mode === 'candidate') {
      const gaps = r.requirements.filter((x) => x.status !== 'matched');
      lower = `<div class="card"><h2 class="card-title"><span class="dot"></span>How to strengthen this resume</h2>
        <div class="sugg">${r.suggestions.map((s) => `<div class="sugg-item ${s.tone}"><b>${esc(s.title)}</b><span>${esc(s.detail)}</span></div>`).join('')}</div>
        ${gaps.length ? `<p class="note">Only add a skill if you genuinely have it. Describe where you used it (project, role, result) so it is easy to find.</p>` : '<p class="note">All listed requirements are visible in this resume.</p>'}</div>`;
    } else {
      const rank = list.findIndex((x) => x.id === c.id) + 1;
      lower = `<div class="card"><h2 class="card-title"><span class="dot"></span>Compared with other candidates <span class="right">Rank ${rank} of ${list.length}</span></h2>
        ${list.map((x, i) => `<div class="rank-row ${x.id === c.id ? 'me' : ''}"><span>${i + 1}</span><span>${esc(x.name)}</span>
          <div class="bar"><i class="bg-${HF.tone(x.result.verdict_key)}" data-w="${x.result.score}" style="width:0"></i></div>
          <b class="s-${HF.tone(x.result.verdict_key)}">${x.result.score}</b></div>`).join('')}
        <p class="note">Ranking supports human review; it does not decide who is selected.</p></div>`;
    }

    main.innerHTML = head + `<div class="chips">${chips}</div>${banners}
      <section class="grid g-two">
        <div class="stack">
          <div class="card"><h2 class="card-title"><span class="dot"></span>Indicative score <span class="right">${esc(c.name)}</span></h2>
            <div class="gauge-wrap">${HF.gauge(r.score, tone)}<span class="badge ${tone}">${esc(r.verdict)}</span>
              <p class="note">Confidence in text extraction: <b>${esc(r.confidence)}</b></p></div></div>
          <div class="card"><h2 class="card-title"><span class="dot"></span>Score breakdown</h2>${comps}
            <p class="note">Score = 50% skills + 25% semantic + 15% experience + 10% education. It reflects the criteria entered, not ability or job performance.</p></div>
        </div>
        <div class="stack">
          <div class="card"><h2 class="card-title"><span class="dot"></span>Requirement evidence <span class="right">${r.skills_matched} of ${r.skills_total} must-haves matched</span></h2>
            <div class="scroll-x"><table class="tbl"><thead><tr><th>Requirement</th><th>Status</th><th>Evidence from resume</th></tr></thead>
            <tbody>${rows || '<tr><td colspan="3" class="note">No requirements set.</td></tr>'}</tbody></table></div></div>
          ${lower}
          <div class="card"><h2 class="card-title"><span class="dot"></span>Resume details</h2>${details}</div>
        </div>
      </section>`;
    main.querySelectorAll('.chip').forEach((b) => b.onclick = () => { HF.select(Number(b.dataset.id)); render(); });
    bindMode();
    HF.animate(main);
  }

  function bindMode() {
    const set = (m) => { mode = m; try { localStorage.setItem('hf_mode', m); } catch (_) {} render(); };
    document.getElementById('mRec').onclick = () => set('recruiter');
    document.getElementById('mCand').onclick = () => set('candidate');
  }

  HF.boot(render);
})();
