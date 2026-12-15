// ── State ──────────────────────────────────────────────────
// Màn hình giới thiệu và thông báo lỗi do máy chủ dựng; file này lo lúc làm bài, tự lưu, nộp bài và xem đáp án.
const DATA = JSON.parse(document.getElementById('take-data').textContent);
const _source  = DATA.source;                 // 'course' | 'admin'
const _info    = DATA.info;                   // thông tin đề trước khi bắt đầu (số câu, lượt làm, kết quả gần nhất)
const _id      = _info?.test.id;
const _aiEnabled = DATA.ai_enabled;
let _test      = (_info || DATA.result).test;
let _sections  = [];   // phần nghe / phần đọc
let _sectionById = {};
let _questions = [];
let _answers   = {};   // { qId: 'A'…'D' | 'TRUE'/'FALSE'/'NOT_GIVEN' | chữ học viên điền }
const _players = {};   // sectionId → { audio, plays, started }
let _resultSections = []; // phần kèm transcript, trả về sau khi nộp bài
let _cur       = 0;
let _timer     = null;
let _submitted = false;
let _reviewData = [];  // from submit response
let _aiResultId = null; // lần làm bài đang xem lại, dùng cho nút AI giải thích
let _attempt    = null;  // lượt làm bài đang mở: { id, deadline_at, answers, audio_plays }
let _deadline   = null;  // mốc hết giờ (ms) theo đồng hồ server
let _serverOffset = 0;   // giờ server − giờ máy, để đồng hồ đếm đúng dù máy chạy lệch giờ
let _savedPlays = {};    // sectionId → số lượt đã nghe (khôi phục khi làm tiếp)
let _dirty = false, _saving = false, _saveTimer = null, _saveFailures = 0;

// ── Utilities ─────────────────────────────────────────────
function showView(name) {
  ['loading', 'intro', 'test', 'result'].forEach(v =>
    document.getElementById('view-' + v)?.classList.toggle('hidden', v !== name));
}

function fmtTime(s) {
  const m = Math.floor(s / 60);
  const sec = s % 60;
  return String(m).padStart(2,'0') + ':' + String(sec).padStart(2,'0');
}

const API_BASE = () => (_source === 'course' ? '/api/user/tests/' : '/api/user/admin-tests/') + _id;

// ── Bắt đầu làm bài ───────────────────────────────────────
async function startAttempt() {
  const btn = document.getElementById('btn-start');
  const errEl = document.getElementById('intro-error');
  const isNew = !_info.attempts.open;
  if (isNew && _test.duration_minutes > 0 && !confirm(`Bắt đầu làm bài? Bạn có ${_test.duration_minutes} phút và đồng hồ bắt đầu chạy ngay.`)) return;
  btn.disabled = true;
  errEl.classList.add('hidden');
  try {
    const res  = await fetch(API_BASE() + '/start', { method: 'POST', credentials: 'include' });
    const json = await res.json();
    if (!json.success) {
      // Hết lượt, hết phiên, đề vừa bị ẩn... : nạp lại trang để máy chủ hiện đúng tình trạng hiện tại
      if (res.status < 500) { if (json.data?.attempts_exhausted) alert(json.message); location.reload(); return; }
      throw new Error(json.message);
    }
    const d = json.data;
    _test        = d.test;
    _sections    = d.sections || [];
    _sectionById = Object.fromEntries(_sections.map(sec => [sec.id, sec]));
    _questions   = d.questions;
    _attempt     = d.attempt;
    _answers     = { ..._attempt.answers };
    _savedPlays  = { ..._attempt.audio_plays };
    _serverOffset = Date.parse(d.server_now) - Date.now();
    _deadline    = _attempt.deadline_at ? Date.parse(_attempt.deadline_at) : null;
    initTest();
  } catch {
    errEl.textContent = 'Không thể kết nối đến máy chủ. Vui lòng thử lại.';
    errEl.classList.remove('hidden');
  } finally {
    btn.disabled = false;
  }
}

// ── Xem lại bài đã nộp (mở từ trang Kết quả học tập) ─────
function showAttempt(d) {
  _submitted = true;
  _questions = d.questions;
  showResult(d);
  const date = new Date(d.submitted_at).toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric' });
  document.getElementById('res-detail').textContent = `${d.correct} / ${d.total} câu đúng · làm lúc ${date}`;
  const back = document.getElementById('btn-back');
  back.href = 'results.html';
  back.textContent = 'Về trang kết quả';
  toggleReview();
}

// ── Init test UI ──────────────────────────────────────────
function renderDueBanner() {
  const el = document.getElementById('due-banner');
  if (!_test.due_at) return;
  const state = EngProDeadline.state(_test.due_at);
  const c = EngProDeadline.COLORS[state];
  el.className = `rounded-xl border px-4 py-2.5 text-sm ${c.bg} ${c.border} ${c.text}`;
  el.innerHTML = `<span class="font-semibold">Hạn nộp: ${EngProDeadline.format(_test.due_at)}</span> · ${EngProDeadline.relative(_test.due_at)}`
    + (state === 'overdue' ? '. Bạn vẫn nộp được, bài sẽ được ghi nhận là nộp muộn.' : '');
}

function initTest() {
  renderDueBanner();
  document.title = _test.title + ' – EngPro';
  document.getElementById('hdr-title').textContent = _test.title;
  document.getElementById('q-total').textContent   = _questions.length;
  document.getElementById('resume-note').classList.toggle('hidden', !_attempt.resumed || !Object.keys(_answers).length);

  // Đồng hồ tính theo mốc hết giờ của server, không đếm lùi từng giây (máy ngủ hay tab bị treo vẫn đúng)
  clearInterval(_timer);
  if (_deadline) {
    document.getElementById('hdr-notimer').classList.add('hidden');
    tickTimer();
    _timer = setInterval(tickTimer, 1000);
  } else {
    document.getElementById('hdr-timer').textContent = '';
    document.getElementById('hdr-notimer').classList.remove('hidden');
  }

  // Nav grid
  buildNavGrid();
  showView('test');
  goQuestion(0);
  _questions.forEach((q, i) => updateNavBtn(i));
  updateProgress();
  setSaveStatus(Object.keys(_answers).length ? 'saved' : '');

  // Rời trang: gửi nốt phần chưa lưu; chỉ hỏi lại khi còn đáp án chưa kịp lưu
  window.onbeforeunload = () => (_submitted || !_dirty ? undefined : 'Một vài đáp án chưa kịp lưu. Bạn có chắc muốn rời trang?');
  window.addEventListener('pagehide', () => saveNow({ keepalive: true }));
  document.addEventListener('visibilitychange', () => { if (document.hidden) saveNow({ keepalive: true }); });
}

function remainingSeconds() {
  return Math.max(0, Math.round((_deadline - (Date.now() + _serverOffset)) / 1000));
}

function tickTimer() {
  const left = remainingSeconds();
  const el = document.getElementById('hdr-timer');
  el.textContent = fmtTime(left);
  el.classList.toggle('text-orange-300', left <= 300 && left > 60);
  el.classList.toggle('text-red-300', left <= 60);
  if (left <= 0) {
    clearInterval(_timer);
    doSubmit({ auto: true });
  }
}

// ── Tự lưu đáp án ────────────────────────────────────────
function setSaveStatus(state) {
  const el = document.getElementById('hdr-save');
  el.textContent = { pending: 'Đang lưu...', saving: 'Đang lưu...', saved: 'Đã lưu', error: 'Chưa lưu được, đang thử lại' }[state] || '';
  el.classList.toggle('text-red-300', state === 'error');
}

function answersPayload() {
  const out = {};
  _questions.forEach(q => { if (_answers[q.id]) out[q.id] = _answers[q.id]; });
  return out;
}

function playsPayload() {
  const plays = { ..._savedPlays };
  Object.entries(_players).forEach(([sid, p]) => { plays[sid] = Math.max(plays[sid] || 0, p.plays); });
  return plays;
}

function markDirty(delay = 1200) {
  if (_submitted) return;
  _dirty = true;
  setSaveStatus('pending');
  clearTimeout(_saveTimer);
  _saveTimer = setTimeout(() => saveNow(), delay);
}

async function saveNow({ keepalive = false } = {}) {
  if (!_attempt || _submitted || !_dirty) return;
  if (_saving && !keepalive) { markDirty(800); return; }
  clearTimeout(_saveTimer);
  _saving = true;
  _dirty = false;
  setSaveStatus('saving');
  try {
    const res = await fetch('/api/user/attempts/' + _attempt.id, {
      method: 'PUT', credentials: 'include', keepalive,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers: answersPayload(), audio_plays: playsPayload() }),
    });
    const json = await res.json().catch(() => ({}));
    if (res.status === 409 && json.data?.expired) { doSubmit({ auto: true }); return; }
    if (res.status === 409 && json.data?.submitted) { reloadAfterSubmitted(); return; }
    if (!json.success) throw new Error(json.message);
    _saveFailures = 0;
    setSaveStatus(_dirty ? 'pending' : 'saved');
  } catch {
    _dirty = true;
    _saveFailures++;
    setSaveStatus('error');
    clearTimeout(_saveTimer);
    _saveTimer = setTimeout(() => saveNow(), Math.min(30000, 3000 * _saveFailures));
  } finally {
    _saving = false;
  }
}

// Lượt này đã được nộp ở nơi khác (tab khác, hoặc server tự nộp khi hết giờ): tải lại để xem kết quả
function reloadAfterSubmitted() {
  _submitted = true;
  window.onbeforeunload = null;
  alert('Lượt làm bài này đã được nộp. Trang sẽ tải lại để hiện kết quả mới nhất.');
  location.reload();
}

// ── Question navigation ───────────────────────────────────
function buildNavGrid() {
  const grid = document.getElementById('qnav-grid');
  grid.innerHTML = _questions.map((q, i) => `
    <button class="qnav-btn" id="qnav-${i}" onclick="goQuestion(${i})">${i+1}</button>
  `).join('');
}

function updateNavBtn(i) {
  const btn = document.getElementById('qnav-' + i);
  if (!btn) return;
  btn.classList.remove('answered','current');
  if (i === _cur) btn.classList.add('current');
  else if (_answers[_questions[i].id]) btn.classList.add('answered');
}

function goQuestion(idx) {
  if (idx < 0 || idx >= _questions.length) return;
  const prev = _cur;
  _cur = idx;
  updateNavBtn(prev);
  updateNavBtn(idx);
  renderQuestion();
  updateProgress();
}

function updateProgress() {
  const answered = Object.keys(_answers).length;
  const total    = _questions.length;
  document.getElementById('ans-count').textContent  = answered;
  document.getElementById('progress-bar').style.width = (answered / total * 100) + '%';
  document.getElementById('q-idx').textContent = _cur + 1;
  document.getElementById('btn-prev').disabled = _cur === 0;
  document.getElementById('btn-next').disabled = _cur === _questions.length - 1;
}

// ── HTML escape (tránh XSS khi dùng innerHTML) ───────────
function esc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// ── Dạng câu hỏi ─────────────────────────────────────────
const TYPE_HINTS = { tfng: 'True / False / Not Given', fill: 'Điền từ' };
const TFNG_OPTIONS = [
  { key: 'TRUE',      badge: 'T',  text: 'True – Đúng' },
  { key: 'FALSE',     badge: 'F',  text: 'False – Sai' },
  { key: 'NOT_GIVEN', badge: 'NG', text: 'Not Given – Không có thông tin' },
];
const BLANK = /_{3,}/;

function optionsFor(q) {
  if (q.question_type === 'tfng') return TFNG_OPTIONS;
  return ['A', 'B', 'C', 'D']
    .map(key => ({ key, badge: key, text: q['option_' + key.toLowerCase()] }))
    .filter(o => o.text);
}

function fmtClock(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  return Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0');
}

function passageHtml(passage) {
  const paragraphs = String(passage || '').split(/\n\s*\n/).map(p => p.trim()).filter(Boolean);
  const labeled = paragraphs.length > 1;
  return paragraphs.map((p, i) => `
    <p class="whitespace-pre-line">${labeled ? `<span class="font-bold text-secondary mr-1.5">${String.fromCharCode(65 + i)}</span>` : ''}${esc(p)}</p>
  `).join('');
}

// ── Khung phần nghe / phần đọc ───────────────────────────
function renderSectionPanel(q) {
  const panel = document.getElementById('section-panel');
  const section = q.section_id ? _sectionById[q.section_id] : null;
  const reading = section?.type === 'reading';
  // Bài đọc: màn hình rộng chia đôi, đoạn văn bên trái, câu hỏi bên phải
  const body = document.getElementById('test-body');
  body.classList.toggle('max-w-3xl', !reading);
  body.classList.toggle('max-w-6xl', reading);
  ['lg:grid', 'lg:grid-cols-2', 'lg:items-start'].forEach(c =>
    document.getElementById('q-area').classList.toggle(c, reading));

  if (!section) {
    panel.classList.add('hidden');
    panel.dataset.section = '';
    return;
  }
  panel.classList.remove('hidden');
  if (panel.dataset.section === String(section.id)) return; // cùng phần: giữ nguyên, không cuộn lại đoạn văn
  panel.dataset.section = section.id;

  const badge = reading
    ? '<span class="shrink-0 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-xs font-bold">Bài đọc</span>'
    : '<span class="shrink-0 px-2 py-0.5 rounded-full bg-blue-50 text-secondary text-xs font-bold">Phần nghe</span>';
  const header = `
    <div class="flex items-center gap-2 mb-2">${badge}
      <p class="text-sm font-semibold text-on-surface truncate">${esc(section.title)}</p>
    </div>
    ${section.instructions ? `<p class="text-sm text-on-surface-variant mb-4 whitespace-pre-line">${esc(section.instructions)}</p>` : ''}`;

  if (reading) {
    panel.className = 'bg-white rounded-2xl border border-outline-variant/40 p-6 max-h-80 overflow-y-auto lg:sticky lg:top-20 lg:max-h-[calc(100vh-7rem)]';
    panel.innerHTML = header + `<div class="space-y-3 text-sm leading-relaxed text-on-surface">${passageHtml(section.passage)}</div>`;
    return;
  }
  panel.className = 'bg-white rounded-2xl border border-outline-variant/40 p-5';
  panel.innerHTML = header + (section.has_audio ? `
    <div class="flex items-center gap-4">
      <button id="player-btn" type="button"
        class="w-12 h-12 shrink-0 rounded-full bg-secondary text-white flex items-center justify-center hover:opacity-90 disabled:opacity-40 disabled:cursor-not-allowed">
        <span class="material-symbols-outlined text-3xl" id="player-icon">play_arrow</span>
      </button>
      <div class="flex-grow min-w-0">
        <input id="player-seek" type="range" min="0" max="1000" value="0" class="w-full accent-secondary" />
        <div class="flex justify-between gap-3 text-xs text-on-surface-variant">
          <span id="player-time">0:00</span><span id="player-plays" class="text-right"></span>
        </div>
      </div>
    </div>` : '<p class="text-sm text-on-surface-variant">Phần này chưa có file nghe.</p>');
  if (section.has_audio) bindPlayer(section);
}

// ── Trình phát audio ─────────────────────────────────────
// max_plays > 0: chỉ được nghe bấy nhiêu lượt và không tua được, giống thi thật
function getPlayer(section) {
  if (_players[section.id]) return _players[section.id];
  const audio = new Audio('/api/sections/' + section.id + '/audio');
  audio.preload = 'metadata';
  const player = { audio, plays: _savedPlays[section.id] || 0, started: false, error: false };
  ['timeupdate', 'play', 'pause', 'loadedmetadata'].forEach(ev =>
    audio.addEventListener(ev, () => updatePlayerUI(section)));
  audio.addEventListener('ended', () => {
    player.started = false;
    audio.currentTime = 0;
    updatePlayerUI(section);
  });
  audio.addEventListener('error', () => { player.error = true; updatePlayerUI(section); });
  _players[section.id] = player;
  return player;
}

function bindPlayer(section) {
  const player = getPlayer(section);
  const limited = section.max_plays > 0;
  document.getElementById('player-btn').addEventListener('click', () => {
    const { audio } = player;
    if (!audio.paused) { audio.pause(); return; }
    if (!player.started) {
      if (limited && player.plays >= section.max_plays) return;
      player.plays++;
      player.started = true;
      markDirty(300); // lưu ngay số lượt đã nghe để tải lại trang không được nghe thêm
    }
    Object.values(_players).forEach(p => { if (p !== player) p.audio.pause(); });
    audio.play().catch(() => {});
  });
  const seek = document.getElementById('player-seek');
  seek.disabled = limited;
  seek.addEventListener('input', () => {
    const duration = player.audio.duration || section.audio_duration;
    if (!limited && duration) player.audio.currentTime = seek.value / 1000 * duration;
  });
  updatePlayerUI(section);
}

function updatePlayerUI(section) {
  if (document.getElementById('section-panel').dataset.section !== String(section.id)) return;
  const btn = document.getElementById('player-btn');
  if (!btn) return;
  const player = getPlayer(section);
  const { audio } = player;
  const duration = Number.isFinite(audio.duration) ? audio.duration : section.audio_duration;
  const limited = section.max_plays > 0;
  const exhausted = limited && !player.started && player.plays >= section.max_plays;

  document.getElementById('player-icon').textContent = audio.paused ? 'play_arrow' : 'pause';
  btn.disabled = exhausted || player.error;
  const seek = document.getElementById('player-seek');
  if (document.activeElement !== seek) seek.value = duration ? audio.currentTime / duration * 1000 : 0;
  document.getElementById('player-time').textContent = fmtClock(audio.currentTime) + ' / ' + fmtClock(duration);

  let plays;
  if (player.error) plays = 'Không phát được file nghe';
  else if (!limited) plays = 'Nghe không giới hạn';
  else if (player.started) plays = `Đang nghe lượt ${player.plays}/${section.max_plays} · không tua được`;
  else if (exhausted) plays = 'Đã hết lượt nghe';
  else plays = `Còn ${section.max_plays - player.plays} lượt nghe · không tua được`;
  document.getElementById('player-plays').textContent = plays;
}

// ── Render question ───────────────────────────────────────
function setAnswer(q, value) {
  if (value) _answers[q.id] = value;
  else delete _answers[q.id];
  updateNavBtn(_cur);
  updateProgress();
  markDirty();
}

function renderQuestion() {
  const q   = _questions[_cur];
  const ans = _answers[q.id] || null;
  renderSectionPanel(q);

  const hint = TYPE_HINTS[q.question_type];
  document.getElementById('q-label').textContent = 'Câu ' + (_cur + 1) + (hint ? ' · ' + hint : '');
  const textEl    = document.getElementById('q-text');
  const container = document.getElementById('q-options');

  if (q.question_type === 'fill') {
    const input = extraCls => `<input id="fill-input" type="text" autocomplete="off" maxlength="200" value="${esc(ans || '')}"
      placeholder="Điền vào đây" class="px-2 py-1 border-0 border-b-2 border-secondary bg-blue-50/60 text-base font-semibold focus:outline-none focus:ring-0 ${extraCls}" />`;
    const match = q.question_text.match(BLANK);
    if (match) {
      // Ô điền nằm ngay tại chỗ trống ___ trong câu hỏi
      textEl.innerHTML = esc(q.question_text.slice(0, match.index))
        + input('inline-block w-44 max-w-full mx-1')
        + esc(q.question_text.slice(match.index + match[0].length));
      container.innerHTML = '';
    } else {
      textEl.textContent = q.question_text;
      container.innerHTML = input('w-full rounded-t-lg');
    }
    const el = document.getElementById('fill-input');
    el.addEventListener('input', () => setAnswer(q, el.value.trim() ? el.value : null));
    el.addEventListener('keydown', e => { if (e.key === 'Enter') goQuestion(_cur + 1); });
    return;
  }

  textEl.textContent = q.question_text;
  // Dùng <div> + data-key, KHÔNG dùng onclick với this.closest (tránh lỗi CSS selector escape)
  container.innerHTML = optionsFor(q).map(o => `
    <div class="opt-label${ans === o.key ? ' selected' : ''}" data-key="${o.key}">
      <span class="opt-key">${o.badge}</span>
      <span class="text-sm text-on-surface leading-snug">${esc(o.text)}</span>
    </div>
  `).join('');

  // Gắn event listener trực tiếp (không qua onclick attribute)
  container.querySelectorAll('.opt-label').forEach(div => {
    div.addEventListener('click', () => {
      container.querySelectorAll('.opt-label').forEach(d =>
        d.classList.toggle('selected', d.dataset.key === div.dataset.key)
      );
      setAnswer(q, div.dataset.key);
    });
  });
}

// ── Submit ────────────────────────────────────────────────
function handleSubmit() {
  const answered   = Object.keys(_answers).length;
  const total      = _questions.length;
  const unanswered = total - answered;
  document.getElementById('submit-msg').textContent =
    `Bạn đã trả lời ${answered} / ${total} câu hỏi.`;
  document.getElementById('submit-unanswered').textContent =
    unanswered > 0 ? `Còn ${unanswered} câu chưa trả lời sẽ bị tính sai.` : '';
  document.getElementById('modal-submit').classList.remove('hidden');
}

function closeSubmitModal() {
  document.getElementById('modal-submit').classList.add('hidden');
}

async function doSubmit({ auto = false } = {}) {
  if (_submitted) return;
  _submitted = true;
  window.onbeforeunload = null;
  clearInterval(_timer);
  clearTimeout(_saveTimer);
  Object.values(_players).forEach(p => p.audio.pause());
  closeSubmitModal();

  const btn = document.getElementById('btn-confirm-submit');
  if (btn) { btn.disabled = true; btn.textContent = 'Đang nộp...'; }
  if (auto) {
    document.querySelector('#view-loading p').textContent = 'Hết giờ làm bài, đang nộp bài...';
    showView('loading');
  }

  try {
    const res  = await fetch(API_BASE() + '/submit', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ attempt_id: _attempt.id, answers: answersPayload() }),
    });
    const json = await res.json();
    if (!json.success) {
      if (res.status === 409 && json.data?.not_open) return reloadAfterSubmitted();
      throw new Error(json.message || 'Lỗi không xác định');
    }
    _questions = json.data.questions || _questions; // thứ tự đã làm, đáp án theo thứ tự gốc để xem lại
    showResult(json.data);
    if (json.data.passed) EngProSound.celebrate();
  } catch (e) {
    _submitted = false;
    if (btn) { btn.disabled = false; btn.textContent = 'Nộp bài'; }
    if (auto) {
      // Hết giờ mà chưa nộp được (mất mạng): thử lại, đáp án đã lưu vẫn được giữ ở server
      document.querySelector('#view-loading p').textContent = 'Chưa nộp được bài, đang thử lại...';
      setTimeout(() => doSubmit({ auto: true }), 5000);
      return;
    }
    alert('Nộp bài thất bại: ' + (e.message || 'Không thể kết nối server') + '. Vui lòng thử lại.');
    if (_deadline) _timer = setInterval(tickTimer, 1000);
  }
}

// ── Result ────────────────────────────────────────────────
function showResult(data) {
  _reviewData = data.review || [];
  _aiResultId = data.result_id || DATA.result_id;
  _resultSections = data.sections || [];
  const passed = data.passed;

  document.getElementById('res-hdr-title').textContent = _test.title;

  // Score circle
  const circle = document.getElementById('score-circle');
  if (passed) {
    circle.classList.add('border-green-500', 'text-green-600');
  } else {
    circle.classList.add('border-red-500', 'text-error');
  }
  document.getElementById('res-score-pct').textContent = data.score + '%';

  // Status
  const statusEl = document.getElementById('res-status-text');
  statusEl.textContent = passed ? 'Đạt yêu cầu' : 'Chưa đạt';
  statusEl.classList.add(passed ? 'text-green-600' : 'text-error');

  if (data.due_at) {
    const late = document.getElementById('res-late');
    late.textContent = (data.is_late ? 'Nộp muộn' : 'Nộp đúng hạn') + ' · hạn ' + EngProDeadline.format(data.due_at);
    late.classList.remove('hidden');
    late.classList.add(...(data.is_late ? ['bg-red-50', 'text-error'] : ['bg-green-50', 'text-green-700']));
  }

  document.getElementById('res-detail').textContent =
    `${data.correct} / ${data.total} câu đúng`;
  const estimate = data.estimate;
  document.getElementById('res-estimate').classList.toggle('hidden', !estimate);
  if (estimate) {
    document.getElementById('res-estimate-label').textContent = estimate.label + ':';
    document.getElementById('res-estimate-value').textContent = estimate.value;
    document.getElementById('res-estimate-scale').textContent = `(thang ${estimate.scale}, chỉ để tham khảo)`;
  }
  document.getElementById('res-expired').classList.toggle('hidden', !data.time_expired);
  const attemptsEl = document.getElementById('res-attempts');
  const retake = document.getElementById('btn-retake');
  if (data.attempts) {
    attemptsEl.textContent = data.attempts.max
      ? `Đã làm ${data.attempts.used}/${data.attempts.max} lượt · điểm cao nhất ${Math.round(data.attempts.best_score)}%`
      : `Đã làm ${data.attempts.used} lượt · điểm cao nhất ${Math.round(data.attempts.best_score)}%`;
    attemptsEl.classList.remove('hidden');
    retake.href = `test-take.html?source=${_source}&id=${_id}`;
    retake.classList.toggle('hidden', !data.attempts.can_start);
  }

  document.getElementById('res-correct').textContent  = data.correct;
  document.getElementById('res-wrong').textContent    = data.total - data.correct;
  document.getElementById('res-pass-pct').textContent = (data.pass_percent || 60) + '%';

  // Back link ("Học tiếp")
  let nextUrl;
  if (_source === 'course') {
    // Khi có lecture_id: truyền from=LECTURE_ID để course-learn tự chọn bài tiếp theo
    nextUrl = 'course-learn.html?id=' + _test.course_id
            + (_test.lecture_id ? '&from=' + _test.lecture_id : '');
  } else {
    nextUrl = _test.type === 'luyen_de' ? 'practice.html' : 'mock-test.html';
  }
  document.getElementById('btn-back').href = nextUrl;

  showView('result');
}

// ── Trợ lý AI giải thích câu làm sai ───────────────────────
async function explainWithAi(questionId, btn) {
  const box = btn.closest('[data-ai-box]');
  btn.disabled = true;
  btn.innerHTML = '<span class="material-symbols-outlined text-base animate-spin" aria-hidden="true">progress_activity</span>Trợ lý AI đang phân tích...';
  try {
    const json = await (await fetch('/api/ai/explain', {
      method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: _source, result_id: Number(_aiResultId), question_id: questionId }),
    })).json();
    if (!json.success) throw new Error(json.message);
    const x = json.data.explanation;
    const block = (title, text, cls = '') => text ? `<div><p class="text-xs font-bold text-primary mb-0.5">${title}</p><p class="text-sm text-on-surface whitespace-pre-line ${cls}">${esc(text)}</p></div>` : '';
    box.innerHTML = `
      <div class="rounded-xl border border-blue-200 bg-blue-50/60 p-4 space-y-3" aria-live="polite">
        <p class="flex items-center gap-1.5 text-xs font-bold text-secondary uppercase tracking-wider">
          <span class="material-symbols-outlined text-base" aria-hidden="true">auto_awesome</span>Trợ lý AI giải thích
        </p>
        ${block('Vì sao đây là đáp án đúng', x.correct_reason)}
        ${block('Vì sao lựa chọn của bạn chưa đúng', x.mistake_reason)}
        ${x.evidence ? `<blockquote class="border-l-4 border-secondary/40 pl-3 text-sm italic text-on-surface">${esc(x.evidence)}</blockquote>` : ''}
        ${block('Mẹo cho lần sau', x.tip)}
        ${x.vocabulary.length ? `<div><p class="text-xs font-bold text-primary mb-1">Từ vựng</p><ul class="flex flex-wrap gap-1.5">${x.vocabulary.map(v =>
          `<li class="px-2 py-1 rounded-lg bg-white border border-outline-variant/50 text-xs"><b>${esc(v.word)}</b>: ${esc(v.meaning)}</li>`).join('')}</ul></div>` : ''}
        <p class="text-[11px] text-on-surface-variant">Nội dung do AI tạo nên có thể chưa chính xác. Đáp án đúng vẫn theo đề của giảng viên; nếu thấy chưa hợp lý, hãy hỏi giảng viên.</p>
      </div>`;
  } catch (e) {
    btn.disabled = false;
    btn.innerHTML = '<span class="material-symbols-outlined text-base" aria-hidden="true">refresh</span>Thử lại';
    const msg = document.createElement('p');
    msg.className = 'text-xs text-error mt-1.5';
    msg.textContent = e.message || 'Không kết nối được trợ lý AI';
    box.querySelector('p.text-error')?.remove();
    box.appendChild(msg);
  }
}

// ── Review answers ────────────────────────────────────────
let _reviewOpen = false;
function toggleReview() {
  _reviewOpen = !_reviewOpen;
  const section = document.getElementById('review-section');
  const btn     = document.getElementById('btn-review');
  section.classList.toggle('hidden', !_reviewOpen);
  btn.textContent = _reviewOpen ? 'Ẩn đáp án' : 'Xem đáp án';
  if (_reviewOpen && !section.dataset.rendered) {
    renderReview();
    section.dataset.rendered = '1';
  }
}

function renderReview() {
  const reviewMap = {};
  _reviewData.forEach(r => { reviewMap[r.id] = r; });
  const sectionById = Object.fromEntries(_resultSections.map(sec => [sec.id, sec]));

  let html = '';
  let lastSection;
  _questions.forEach((q, i) => {
    if (q.section_id !== lastSection) {
      lastSection = q.section_id;
      const section = sectionById[q.section_id];
      if (section) html += reviewSectionHeader(section);
      else if (_resultSections.length) html += '<p class="text-xs font-bold text-on-surface-variant uppercase tracking-wider pt-2">Câu hỏi lẻ</p>';
    }
    html += reviewQuestion(q, i, reviewMap[q.id] || {});
  });
  document.getElementById('review-list').innerHTML = html;
}

// Sau khi nộp bài học viên được xem transcript phần nghe và đọc lại bài đọc
function reviewSectionHeader(section) {
  const listening = section.type === 'listening';
  const material = listening ? section.transcript : section.passage;
  return `
    <div class="bg-white rounded-2xl border border-outline-variant/40 p-5">
      <div class="flex items-center gap-2">
        <span class="shrink-0 px-2 py-0.5 rounded-full text-xs font-bold ${listening ? 'bg-blue-50 text-secondary' : 'bg-emerald-50 text-emerald-700'}">${listening ? 'Phần nghe' : 'Bài đọc'}</span>
        <p class="text-sm font-semibold text-on-surface truncate">${esc(section.title)}</p>
      </div>
      ${material ? `
        <details class="mt-3">
          <summary class="text-sm font-semibold text-secondary cursor-pointer">${listening ? 'Xem transcript' : 'Xem lại bài đọc'}</summary>
          <div class="mt-3 space-y-3 text-sm leading-relaxed text-on-surface">
            ${listening ? `<p class="whitespace-pre-line">${esc(material)}</p>` : passageHtml(material)}
          </div>
        </details>` : ''}
    </div>`;
}

function reviewQuestion(q, i, rv) {
  const isCorrect = rv.is_correct;
  const noAnswer  = !rv.chosen;
  let body;
  if (q.question_type === 'fill') {
    body = `
      <div class="space-y-1.5 text-sm">
        ${noAnswer ? '' : `<p>Bạn điền: <span class="font-semibold ${isCorrect ? 'text-green-600' : 'text-error'}">${esc(rv.chosen)}</span></p>`}
        <p>Đáp án được chấp nhận: <span class="font-semibold text-green-600">${(rv.accepted_answers || []).map(esc).join(' / ')}</span></p>
      </div>`;
  } else {
    const chosen = String(rv.chosen || '').toUpperCase();
    body = '<div class="space-y-2">' + optionsFor(q).map(o => {
      let cls = 'opt-label';
      const isCorrectOpt  = o.key === rv.correct_answer;
      const isWrongChosen = o.key === chosen && !isCorrect;
      if (isCorrectOpt)  cls += ' show-correct';
      if (isWrongChosen) cls += ' wrong';
      const badge = isCorrectOpt
        ? '<span class="ml-auto text-xs font-bold text-green-600 shrink-0">Đúng</span>'
        : (isWrongChosen ? '<span class="ml-auto text-xs font-bold text-error shrink-0">Bạn chọn</span>' : '');
      return `<div class="${cls}" style="pointer-events:none;cursor:default">
        <span class="opt-key">${o.badge}</span>
        <span class="text-sm text-on-surface leading-snug flex-grow">${esc(o.text)}</span>
        ${badge}
      </div>`;
    }).join('') + '</div>';
  }

  const borderCls = isCorrect ? 'border-green-200' : (noAnswer ? 'border-outline-variant/40' : 'border-red-200');
  const numCls    = isCorrect ? 'bg-green-100 text-green-700' : (noAnswer ? 'bg-gray-100 text-gray-500' : 'bg-red-100 text-error');
  return `
    <div class="bg-white rounded-2xl border ${borderCls} p-5">
      <div class="flex items-start gap-3 mb-4">
        <span class="shrink-0 w-7 h-7 rounded-full text-xs font-bold flex items-center justify-center ${numCls}">
          ${i + 1}
        </span>
        <p class="text-sm font-semibold text-on-surface leading-snug whitespace-pre-line">${esc(q.question_text)}</p>
      </div>
      ${body}
      ${noAnswer ? '<p class="text-xs text-on-surface-variant mt-2">Bạn không trả lời câu này.</p>' : ''}
      ${!isCorrect && _aiEnabled && _aiResultId ? `
        <div class="mt-3" data-ai-box="${q.id}">
          <button type="button" onclick="explainWithAi(${q.id}, this)"
            class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-50 text-secondary text-xs font-semibold hover:bg-blue-100">
            <span class="material-symbols-outlined text-base" aria-hidden="true">auto_awesome</span>${noAnswer ? 'AI giải thích đáp án đúng' : 'AI giải thích vì sao sai'}
          </button>
        </div>` : ''}
    </div>`;
}

// ── Confirm exit ──────────────────────────────────────────
async function confirmExit() {
  if (_submitted) { history.back(); return; }
  const timerNote = _deadline ? '\nĐồng hồ vẫn tiếp tục chạy trong lúc bạn rời trang.' : '';
  if (!confirm('Thoát khỏi bài làm?\nĐáp án đã được lưu, bạn có thể mở lại bài để làm tiếp.' + timerNote)) return;
  await saveNow();
  window.onbeforeunload = null;
  location.href = DATA.back;
}

// ── Start ─────────────────────────────────────────────────
if (DATA.result) showAttempt(DATA.result);
