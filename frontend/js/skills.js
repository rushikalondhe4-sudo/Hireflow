/* Skills page – requirement coverage matrix, detected skills, normalised skill library */
(function () {
  const { esc } = HF;
  let lib = null;
  const ui = { q: '', cat: 'All', test: '' };

  function matrix(job, list) {
    if (!list.length) return HF.emptyCard('Upload resumes to see how each requirement is covered.');
    const reqs = list[0].result.requirements;
    if (!reqs.length) return '<p class="note">No requirements set yet. Add must-have skills on the Candidates page.</p>';
    const cols = `minmax(110px,150px) repeat(${list.length}, minmax(62px,1fr))`;
    let html = `<div class="matrix" style="grid-template-columns:${cols}"><div></div>` +
      list.map((c) => `<div class="h" title="${esc(c.name)}">${esc(HF.first(c.name))}</div>`).join('');
    reqs.forEach((rq, i) => {
      html += `<div class="r">${esc(rq.skill)} <span class="kind">${rq.kind === 'must' ? '' : '(nice)'}</span></div>`;
      list.forEach((c) => {
        const it = c.result.requirements[i];
        const sym = it.status === 'matched' ? '✓' : it.status === 'related' ? '~' : '✕';
        const tip = it.status === 'missing' ? 'Not found' : (it.via ? `via ${it.via}: ` : '') + it.evidence;
        html += `<div class="cell ${it.status}" title="${esc(tip)}">${sym}</div>`;
      });
    });
    return html + `</div><div class="legend"><span><b class="s-good">✓</b> Found (direct or via a tool that implies it)</span>
      <span><b class="s-warn">~</b> Related skill only (half credit)</span><span><b class="s-bad">✕</b> Not found</span></div>`;
  }

  function cloud() {
    const counts = {};
    HF.state.candidates.forEach((c) => c.result.skills_found.forEach((s) => { counts[s] = (counts[s] || 0) + 1; }));
    const items = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 40);
    if (!items.length) return '<p class="note">No skills detected yet.</p>';
    const max = items[0][1];
    return `<div class="cloud">${items.map(([s, n]) =>
      `<span style="font-size:${(11 + (n / max) * 4).toFixed(1)}px" title="${n} resume(s)">${esc(s)} <small>×${n}</small></span>`).join('')}</div>`;
  }

  function libraryHtml(req) {
    const cats = ['All', ...new Set(lib.map((s) => s.category))];
    const q = ui.q.toLowerCase();
    const items = lib.filter((s) => (ui.cat === 'All' || s.category === ui.cat) &&
      (!q || s.name.toLowerCase().includes(q) || s.aliases.some((a) => a.toLowerCase().includes(q))));
    // normaliser
    const t = ui.test.trim().toLowerCase();
    let hit = '';
    if (t) {
      const f = lib.find((s) => s.name.toLowerCase() === t || s.aliases.some((a) => a.toLowerCase() === t));
      hit = f ? `<span class="badge good">“${esc(ui.test.trim())}” → ${esc(f.name)}</span>`
        : `<span class="badge warn">“${esc(ui.test.trim())}” is not in the library – it will be matched as written</span>`;
    }
    return `
      <div class="tbl-tools"><input id="libQ" class="in" placeholder="Search skills or aliases" value="${esc(ui.q)}" aria-label="Search skills">
        <select id="libCat" class="in" aria-label="Category">${cats.map((c) => `<option ${c === ui.cat ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></div>
      <div class="tbl-tools"><input id="libTest" class="in" placeholder="Try the normaliser, e.g. ReactJS, k8s, a11y" value="${esc(ui.test)}" aria-label="Normaliser input">
        <div style="flex:0 0 auto;align-self:center">${hit}</div></div>
      <div class="lib-grid">${items.map((s) => `
        <div class="skill-card ${req.has(s.name.toLowerCase()) ? 'req' : ''}"><b>${esc(s.name)}</b><small>${esc(s.category)}${req.has(s.name.toLowerCase()) ? ' · in requirements' : ''}</small>
          <div class="al">${esc(s.aliases.slice(0, 6).join(', '))}</div>
          ${s.implies.length ? `<div class="al" style="color:#5eead4">implies: ${esc(s.implies.join(', '))}</div>` : ''}</div>`).join('') ||
        '<p class="note">No skills match.</p>'}</div>
      <p class="note">${items.length} of ${lib.length} skills shown. Tools that imply a broader skill (e.g. Jest → Testing) count as direct evidence.</p>`;
  }

  function render() {
    const { job } = HF.state, list = HF.sorted();
    const req = new Set(list.length ? list[0].result.requirements.map((r) => r.skill.toLowerCase())
      : job.must_have.map((s) => s.toLowerCase()));
    const main = document.getElementById('main');
    main.innerHTML = `
      <section class="page-head"><div><h1 class="title">Skills</h1>
        <p class="sub">Requirement coverage across candidates and the normalised skill library.</p></div>
        <div class="head-actions"><button class="btn btn-primary" id="uploadBtn">Upload resume</button></div></section>
      <section class="grid g-two-eq">
        <div class="card"><h2 class="card-title"><span class="dot"></span>Requirement coverage <span class="right">${esc(job.title)}</span></h2>${matrix(job, list)}</div>
        <div class="card"><h2 class="card-title"><span class="dot"></span>Skills detected across resumes</h2>${cloud()}</div>
      </section>
      <section class="card"><h2 class="card-title"><span class="dot"></span>Skill library <span class="right">${lib ? lib.length : 0} skills</span></h2>
        <div id="libBox">${lib ? libraryHtml(req) : '<p class="note">Loading…</p>'}</div></section>`;
    HF.bindEmpty(main);
    document.getElementById('uploadBtn').onclick = () => HF.openUpload();
    const box = document.getElementById('libBox');
    const redraw = () => HF.keepFocus(() => { box.innerHTML = libraryHtml(req); wire(); });
    const wire = () => {
      document.getElementById('libQ').oninput = (e) => { ui.q = e.target.value; redraw(); };
      document.getElementById('libCat').onchange = (e) => { ui.cat = e.target.value; redraw(); };
      document.getElementById('libTest').oninput = (e) => { ui.test = e.target.value; redraw(); };
    };
    if (lib) wire();
  }

  HF.boot(async () => {
    if (!lib) { try { lib = (await HF.api('/api/skills')).skills; } catch (e) { HF.toast(e.message, 'err'); lib = []; } }
    render();
  });
})();
