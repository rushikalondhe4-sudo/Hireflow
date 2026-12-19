/* Hireflow Assistant – floating chat widget (talks to /api/chat; the API key stays on the server) */
(function () {
  'use strict';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const base = () => (window.HF && HF.apiBase) || '';
  const KEY = 'hf_chat_v1';
  const SUGGEST = [
    'Who is the top candidate and why?',
    'Explain how the ATS score is calculated',
    'Which skills are most often missing?',
    'Give me 3 interview questions for this role',
  ];
  let msgs = [], busy = false, open = false;
  try { msgs = JSON.parse(sessionStorage.getItem(KEY) || '[]').filter((m) => m && m.role && m.content); } catch (_) {}
  const save = () => { try { sessionStorage.setItem(KEY, JSON.stringify(msgs.slice(-40))); } catch (_) {} };

  /* small, safe markdown: escape first, then format */
  function md(src) {
    let t = esc(src);
    const codes = [];
    t = t.replace(/```(?:\w+)?\n?([\s\S]*?)```/g, (_, c) => { codes.push(c); return `\u0000${codes.length - 1}\u0000`; });
    t = t.replace(/`([^`\n]+)`/g, '<code>$1</code>')
         .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
         .replace(/(^|[\s(])_([^_\n]+)_(?=[\s).,!?]|$)/g, '$1<em>$2</em>');
    const out = []; let list = null;
    const close = () => { if (list) { out.push(`</${list}>`); list = null; } };
    t.split('\n').forEach((line) => {
      let m;
      if ((m = line.match(/^\s*[-*•]\s+(.*)/))) { if (list !== 'ul') { close(); out.push('<ul>'); list = 'ul'; } out.push(`<li>${m[1]}</li>`); }
      else if ((m = line.match(/^\s*\d+[.)]\s+(.*)/))) { if (list !== 'ol') { close(); out.push('<ol>'); list = 'ol'; } out.push(`<li>${m[1]}</li>`); }
      else if ((m = line.match(/^#{1,4}\s+(.*)/))) { close(); out.push(`<p><strong>${m[1]}</strong></p>`); }
      else if (!line.trim()) { close(); }
      else { close(); out.push(`<p>${line}</p>`); }
    });
    close();
    return out.join('').replace(/\u0000(\d+)\u0000/g, (_, i) => `<pre>${codes[Number(i)].trim()}</pre>`);
  }

  const root = document.createElement('div');
  root.id = 'hfChat';
  root.innerHTML = `
    <button class="chat-fab" id="chatFab" aria-label="Open Hireflow Assistant" aria-expanded="false">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>
      <span>Ask AI</span></button>
    <section class="chat-panel" id="chatPanel" role="dialog" aria-label="Hireflow Assistant" hidden>
      <header class="chat-head"><div><b>Hireflow Assistant</b><small id="chatModel">Powered by Gemini</small></div>
        <div class="chat-head-actions"><button id="chatClear" title="Clear conversation" aria-label="Clear conversation">Clear</button>
          <button id="chatClose" title="Close" aria-label="Close chat">×</button></div></header>
      <div class="chat-log" id="chatLog" aria-live="polite"></div>
      <div class="chat-suggest" id="chatSuggest"></div>
      <form class="chat-form" id="chatForm">
        <textarea id="chatInput" rows="1" maxlength="4000" placeholder="Ask me anything…" aria-label="Message"></textarea>
        <button class="btn btn-primary" id="chatSend" type="submit">Send</button></form>
      <p class="chat-foot">Answers may be wrong; verify important facts. Final hiring decisions stay with people. Candidate scores and evidence are sent to Google Gemini to answer.</p>
    </section>`;
  document.body.appendChild(root);
  const $ = (id) => root.querySelector('#' + id);

  function selectedId() {
    try { return (window.HF && HF.state && HF.state.candidates && HF.state.candidates.length) ? HF.selectedId() : null; } catch (_) { return null; }
  }

  function draw() {
    const log = $('chatLog');
    if (!msgs.length) {
      log.innerHTML = `<div class="chat-msg bot"><div class="bubble"><p>Hi! I can explain this project and your current candidates, and I can also answer general questions.</p></div></div>`;
    } else {
      log.innerHTML = msgs.map((m) => `<div class="chat-msg ${m.role === 'user' ? 'me' : 'bot'}${m.error ? ' err' : ''}">
        <div class="bubble">${m.role === 'user' ? `<p>${esc(m.content).replace(/\n/g, '<br>')}</p>` : md(m.content)}</div></div>`).join('');
    }
    if (busy) log.insertAdjacentHTML('beforeend', '<div class="chat-msg bot"><div class="bubble typing"><i></i><i></i><i></i></div></div>');
    log.scrollTop = log.scrollHeight;
    $('chatSuggest').innerHTML = msgs.length ? '' : SUGGEST.map((s) => `<button type="button" class="chip">${esc(s)}</button>`).join('');
    $('chatSuggest').querySelectorAll('.chip').forEach((b) => b.onclick = () => send(b.textContent));
    $('chatSend').disabled = busy;
  }

  async function send(text) {
    text = (text || '').trim();
    if (!text || busy) return;
    msgs.push({ role: 'user', content: text });
    $('chatInput').value = ''; autosize();
    busy = true; save(); draw();
    // errors are shown in the log but never sent back to the model
    const history = msgs.filter((m) => !m.error).map(({ role, content }) => ({ role, content }));
    try {
      const res = await fetch(base() + '/api/chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: history, selected_id: selectedId() }),
      });
      let data = {};
      try { data = await res.json(); } catch (_) {}
      if (!res.ok) {
        const d = data.detail;
        throw new Error(typeof d === 'string' ? d : 'Something went wrong. Please try again.');
      }
      msgs.push({ role: 'assistant', content: data.reply });
      if (data.model) $('chatModel').textContent = 'Powered by ' + data.model;
    } catch (e) {
      const offline = e instanceof TypeError;
      msgs.push({ role: 'assistant', error: true, content: offline ? 'Cannot reach the Hireflow server. Make sure it is still running.' : e.message });
    }
    busy = false; save(); draw();
  }

  function autosize() {
    const t = $('chatInput'); t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight, 110) + 'px';
  }
  function toggle(show) {
    open = show;
    $('chatPanel').hidden = !show;
    $('chatFab').setAttribute('aria-expanded', String(show));
    root.classList.toggle('open', show);
    if (show) { draw(); setTimeout(() => $('chatInput').focus(), 30); checkStatus(); }
  }
  async function checkStatus() {
    try {
      const s = await (await fetch(base() + '/api/chat/status')).json();
      $('chatModel').textContent = 'Powered by ' + s.model;
      const warn = root.querySelector('.chat-setup');
      if (!s.configured && !warn) {
        $('chatLog').insertAdjacentHTML('beforebegin',
          '<div class="chat-setup">Gemini key not set. Copy <code>.env.example</code> to <code>.env</code>, paste your key in <code>GEMINI_API_KEY</code>, then restart the app.</div>');
      } else if (s.configured && warn) warn.remove();
    } catch (_) {}
  }

  $('chatFab').onclick = () => toggle(!open);
  $('chatClose').onclick = () => toggle(false);
  $('chatClear').onclick = () => { msgs = []; save(); draw(); };
  $('chatForm').onsubmit = (e) => { e.preventDefault(); send($('chatInput').value); };
  $('chatInput').addEventListener('input', autosize);
  $('chatInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send($('chatInput').value); }
    if (e.key === 'Escape') toggle(false);
  });
  draw();
})();
