// Danh sách bài giảng do máy chủ dựng; file này lo video, tiến độ xem, tài liệu, hỏi đáp và trợ lý AI của bài đang mở.
const DATA = JSON.parse(document.getElementById('course-data').textContent);
const params          = new URLSearchParams(window.location.search);
const FROM_LECTURE_ID = params.get('from');    // từ test-take: mở bài tiếp theo sau bài này
const LECTURE_ID      = params.get('lecture'); // từ Học tập của tôi: mở đúng bài học tiếp theo

const _lectures  = DATA.lectures;
const _tests     = DATA.tests;
const _materials = DATA.materials;
const _feedback  = DATA.feedback;                      // nhận xét GV theo bài giảng
const _passedTestIds = new Set(DATA.passed_test_ids);  // các bài kiểm tra đã đạt
const _progress  = Object.fromEntries(DATA.lecture_progress.map(p => [p.lecture_id, p])); // { completed, watched_seconds, last_position }
const _videoCompletePercent = DATA.video_complete_percent; // % video phải xem để hoàn thành bài
const _aiEnabled = DATA.ai_enabled;
let _currentIdx  = 0;

// Bài mở đầu tiên: ?from= thì bài kế sau bài đó (không có thì chính nó), ?lecture= thì đúng bài đó nếu đã mở khóa
function firstLecture() {
  if (FROM_LECTURE_ID) {
    const from = _lectures.findIndex(l => l.id == FROM_LECTURE_ID);
    return from < 0 ? 0 : Math.min(from + 1, _lectures.length - 1);
  }
  const idx = _lectures.findIndex(l => l.id == LECTURE_ID);
  return idx >= 0 && _lectures[idx].unlocked ? idx : 0;
}

function showToast(msg, type = 'info') {
  const existing = document.getElementById('toast-msg');
  if (existing) existing.remove();
  const t = document.createElement('div');
  t.id = 'toast-msg';
  const bg = { success:'bg-green-600', error:'bg-error', info:'bg-secondary' }[type] || 'bg-secondary';
  t.className = `fixed bottom-6 right-6 z-50 px-5 py-3 rounded-2xl shadow-xl text-sm font-semibold text-white flex items-center gap-2 ${bg}`;
  t.textContent = msg; // tên bài kiểm tra do giảng viên nhập, không chèn như HTML
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

async function markLectureComplete(lectureId) {
  try {
    const res  = await fetch('/api/user/lectures/' + lectureId + '/complete', {
      method: 'POST', credentials: 'include'
    });
    const json = await res.json();
    if (json.success) {
      const wasCompleted = _progress[lectureId]?.completed;
      _progress[lectureId] = { ...(_progress[lectureId] || {}), completed: 1 };
      setCourseProgress(json.data.progress_percent);
      if (!wasCompleted) refreshSidebar();
    }
  } catch {}
}

function setCourseProgress(pct) {
  document.getElementById('progress-pct').textContent = pct + '%';
  document.getElementById('progress-bar').style.width = pct + '%';
}

function highlightLecture() {
  document.querySelectorAll('.lecture-item').forEach((el, i) => el.classList.toggle('active', i === _currentIdx));
}

// Nạp lại danh sách để cập nhật trạng thái hoàn thành, giữ vị trí cuộn và bài đang mở
async function refreshSidebar() {
  const top = document.getElementById('lecture-list').scrollTop;
  try { await refreshParts(['lecture-list']); } catch { return; }
  document.getElementById('lecture-list').scrollTop = top;
  highlightLecture();
}

function selectLecture(idx) {
  if (idx < 0 || idx >= _lectures.length) return;
  // Kiểm tra bài có bị khóa không
  if (!_lectures[idx].unlocked) {
    const prevLec  = _lectures[idx - 1];
    const prevTest = _tests.find(t => t.lecture_id == prevLec.id);
    showToast(`Hoàn thành bài kiểm tra "${prevTest?.title || 'bài trước'}" để mở khóa`, 'error');
    return;
  }
  _currentIdx = idx;
  const l = _lectures[idx];

  highlightLecture();
  // Điện thoại: danh sách nằm dưới video nên cuộn lên đầu trang để thấy video của bài vừa chọn
  if (window.matchMedia('(max-width: 767px)').matches) window.scrollTo({ top: 0, behavior: 'smooth' });
  else document.getElementById('lec-item-' + idx)?.scrollIntoView({ block: 'nearest' });

  document.getElementById('player-area').classList.remove('hidden');
  document.getElementById('player-area').classList.add('flex');

  // Điền thông tin
  document.getElementById('lecture-title-main').textContent  = l.title;
  document.getElementById('lecture-skill-badge').textContent = l.skill;
  document.getElementById('lecture-desc').textContent        = l.description || '';
  document.getElementById('lecture-duration').textContent    = l.duration_minutes ? l.duration_minutes + ' phút' : '—';

  setupLectureVideo(l);
  renderLectureResources(l);
  mountLectureQa(l);

  // Prev/Next buttons
  const btnPrev = document.getElementById('btn-prev');
  const btnNext = document.getElementById('btn-next');
  btnPrev.disabled = (idx === 0);
  const isLast = (idx === _lectures.length - 1);
  // Kiểm tra bài hiện tại có test chưa pass không
  const curTest     = _tests.find(t => t.lecture_id == l.id);
  const testBlocked = curTest && !_passedTestIds.has(curTest.id);
  if (isLast) {
    btnNext.disabled = true;
    btnNext.innerHTML = 'Bài tiếp theo <span class="material-symbols-outlined text-base">arrow_forward</span>';
  } else if (testBlocked) {
    btnNext.disabled = false;
    btnNext.innerHTML = 'Làm bài kiểm tra trước';
    btnNext.onclick = () => {
      showToast(`Cần hoàn thành bài kiểm tra "${curTest.title}" để tiếp tục`, 'error');
      // Scroll đến bài kiểm tra
      const resEl = document.getElementById('lecture-resources');
      resEl?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    };
  } else {
    btnNext.disabled = false;
    btnNext.innerHTML = 'Bài tiếp theo <span class="material-symbols-outlined text-base">arrow_forward</span>';
    btnNext.onclick = () => goNext();
  }

  // Bài không có test và không có video → mở ra là tính đã xem.
  // Bài có video thì phải xem đủ (xem phần theo dõi video bên dưới).
  if (!curTest && !l.video_path) {
    markLectureComplete(l.id);
  }
}

function esc(value) {
  return String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function fmtFileSize(bytes) {
  if (!bytes) return '';
  return bytes > 1048576 ? (bytes / 1048576).toFixed(1) + ' MB' : Math.ceil(bytes / 1024) + ' KB';
}

// Dòng hạn nộp trong thẻ bài kiểm tra (hạn mềm: quá hạn vẫn nộp được)
function dueLine(lecture, test) {
  if (!lecture.due_at) return '';
  if (_passedTestIds.has(test.id)) {
    return `<p class="text-xs text-green-700 mt-1">Đã đạt · hạn ${EngProDeadline.format(lecture.due_at)}</p>`;
  }
  const state = EngProDeadline.state(lecture.due_at);
  return `
    <p class="text-xs font-semibold mt-1 ${EngProDeadline.COLORS[state].text}">
      Hạn nộp: ${EngProDeadline.format(lecture.due_at)} · ${EngProDeadline.relative(lecture.due_at)}
    </p>
    ${state === 'overdue' ? '<p class="text-[11px] text-error mt-0.5">Vẫn nộp được nhưng bài sẽ được ghi nhận là nộp muộn.</p>' : ''}`;
}

// Cột bên phải: bài kiểm tra (việc cần làm tiếp) → tài liệu → nhận xét GV → trợ lý AI
function renderLectureResources(l) {
  const test = _tests.find(t => t.lecture_id == l.id);
  const mats = _materials.filter(m => m.lecture_id == l.id);
  const fb   = _feedback.find(f => f.lecture_id == l.id);
  const cards = [];

  if (test) {
    const hasQ = (test.num_questions || 0) > 0;
    const videoWatched = !l.video_path || !!_progress[l.id]?.completed;
    let action;
    if (!hasQ) {
      action = `<span class="shrink-0 text-xs font-semibold text-amber-700 bg-amber-100 px-3 py-1.5 rounded-xl">Chưa có câu hỏi</span>`;
    } else if (!videoWatched) {
      action = `<span class="shrink-0 flex items-center gap-1 text-xs font-semibold text-on-surface-variant bg-white border border-outline-variant/60 px-3 py-1.5 rounded-xl"
                      title="Xem ít nhất ${_videoCompletePercent}% video để mở bài kiểm tra">
                  <span class="material-symbols-outlined text-sm">lock</span>Xem đủ ${_videoCompletePercent}% video
                </span>`;
    } else {
      action = `<a href="test-take.html?source=course&id=${test.id}"
                   class="shrink-0 text-xs font-semibold text-white bg-amber-500 hover:bg-amber-600 px-3 py-1.5 rounded-xl transition-colors">
                   Làm bài
                </a>`;
    }
    cards.push(`
      <div class="flex flex-wrap items-center gap-3 p-4 bg-amber-50 border border-amber-200 rounded-2xl">
        <div class="flex-1 min-w-[9rem]">
          <p class="text-xs font-bold text-amber-700 uppercase tracking-wider mb-0.5">Bài kiểm tra</p>
          <p class="text-sm font-semibold text-on-surface">${esc(test.title)}</p>
          <p class="text-xs text-on-surface-variant mt-0.5">${test.num_questions} câu · ${test.duration_minutes} phút · Đạt ${test.pass_percent}%</p>
          ${dueLine(l, test)}
        </div>
        ${action}
      </div>`);
  }

  if (mats.length) {
    cards.push(`
      <div class="p-4 bg-blue-50 border border-blue-200 rounded-2xl">
        <p class="text-xs font-bold text-secondary uppercase tracking-wider mb-1">Tài liệu bài học (${mats.length})</p>
        <div class="divide-y divide-blue-200/70">
          ${mats.map(m => `
            <a href="/${esc(m.filepath)}" download="${esc(m.filename)}" class="flex items-center gap-3 py-2.5 group">
              <span class="material-symbols-outlined text-secondary text-xl shrink-0">description</span>
              <div class="flex-grow min-w-0">
                <p class="text-sm font-semibold text-on-surface truncate group-hover:text-secondary">${esc(m.filename)}</p>
                <p class="text-xs text-on-surface-variant truncate">${[m.description, fmtFileSize(m.filesize)].filter(Boolean).map(esc).join(' · ')}</p>
              </div>
              <span class="material-symbols-outlined text-secondary text-xl shrink-0 group-hover:scale-110 transition-transform">download</span>
            </a>`).join('')}
        </div>
      </div>`);
  }

  if (fb) {
    const date = new Date(fb.updated_at).toLocaleDateString('vi-VN', { day:'2-digit', month:'2-digit', year:'numeric' });
    cards.push(`
      <div class="p-4 bg-white border border-outline-variant/40 rounded-2xl">
        <p class="text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-2">Nhận xét của giảng viên</p>
        <p class="text-sm text-on-surface leading-relaxed whitespace-pre-line border-l-2 border-secondary pl-3">${esc(fb.content)}</p>
        <p class="text-xs text-on-surface-variant mt-2">${esc(fb.teacher_name)} · ${date}</p>
      </div>`);
  }

  // Trợ lý AI của bài giảng: hỏi đáp nhanh và gợi ý ôn tập theo câu làm sai
  cards.push(`
    <div class="p-4 bg-white border border-secondary/30 rounded-2xl">
      <p class="flex items-center gap-1.5 text-xs font-bold text-secondary uppercase tracking-wider mb-1">
        <span class="material-symbols-outlined text-base" aria-hidden="true">auto_awesome</span>Trợ lý học tập AI
      </p>
      <p class="text-xs text-on-surface-variant leading-relaxed">
        ${_aiEnabled
          ? 'Hỏi cách làm, ngữ pháp và từ vựng trong bài. Trợ lý đọc tài liệu của bài để trả lời và không đưa đáp án bài kiểm tra.'
          : 'Trung tâm chưa bật trợ lý AI nên phần này tạm khóa. Bạn vẫn hỏi giảng viên ở mục Hỏi đáp bên dưới được.'}
      </p>
      ${_aiEnabled ? `
        <div class="mt-3">
          <button type="button" onclick="openAiAsk(${l.id})"
            class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-secondary text-white text-xs font-semibold rounded-xl hover:opacity-90">
            <span class="material-symbols-outlined text-sm" aria-hidden="true">chat</span>Hỏi trợ lý
          </button>
        </div>` : ''}
    </div>`);

  document.getElementById('lecture-resources').innerHTML = cards.join('');
}

// ── Video bài giảng & theo dõi thời gian xem ─────────────
// Chỉ ghi nhận những đoạn học viên thực sự phát; đoạn tua qua không được tính.
// Các đoạn [giây bắt đầu, giây kết thúc] được gửi lên server định kỳ, khi tạm dừng và khi rời trang.
const video = document.getElementById('lecture-video');
let _watch = null; // { lectureId, ranges, segStart, lastTime, dirty }

function setupLectureVideo(l) {
  // Bấm lại đúng bài đang xem thì không tải lại video
  if (l.video_path && _watch?.lectureId === l.id) { updateWatchUI(l); return; }
  flushWatch(true); // gửi nốt phần đã xem của bài trước khi đổi video
  const wrap    = document.getElementById('video-wrap');
  const missing = document.getElementById('video-missing');
  if (!l.video_path) {
    _watch = null;
    video.pause();
    video.removeAttribute('src');
    video.load();
    wrap.classList.add('hidden');
    missing.classList.remove('hidden');
    document.getElementById('video-missing-text').textContent = 'Bài giảng này chưa có video.';
    updateWatchUI(l);
    return;
  }
  wrap.classList.remove('hidden');
  missing.classList.add('hidden');
  _watch = { lectureId: l.id, ranges: [], segStart: null, lastTime: 0, dirty: false };
  video.src = '/api/lectures/' + l.id + '/video';
  updateWatchUI(l);
}

// Xem tiếp từ chỗ dừng lần trước
video.addEventListener('loadedmetadata', () => {
  const p = _watch && _progress[_watch.lectureId];
  if (p?.last_position > 5 && p.last_position < video.duration - 10) video.currentTime = p.last_position;
});

video.addEventListener('error', () => {
  if (!video.getAttribute('src')) return;
  document.getElementById('video-wrap').classList.add('hidden');
  document.getElementById('video-missing').classList.remove('hidden');
  document.getElementById('video-missing-text').textContent = 'Không phát được video. Vui lòng tải lại trang hoặc báo giảng viên.';
});

function closeSegment() {
  if (!_watch || _watch.segStart === null) return;
  if (_watch.lastTime > _watch.segStart) _watch.ranges.push([_watch.segStart, _watch.lastTime]);
  _watch.segStart = null;
}

video.addEventListener('play', () => {
  if (!_watch) return;
  _watch.segStart = _watch.lastTime = video.currentTime;
});
video.addEventListener('timeupdate', () => {
  if (!_watch || video.paused || video.seeking) return;
  const t = video.currentTime;
  const step = t - _watch.lastTime;
  // Bước nhảy âm hoặc quá lớn nghĩa là vừa tua → bắt đầu đoạn mới
  if (_watch.segStart === null || step < 0 || step > 2) {
    closeSegment();
    _watch.segStart = t;
  }
  _watch.lastTime = t;
  _watch.dirty = true;
});
video.addEventListener('seeking', closeSegment);
video.addEventListener('pause', () => { closeSegment(); flushWatch(); });
video.addEventListener('ended', () => { closeSegment(); flushWatch(); });
setInterval(() => { if (!video.paused) flushWatch(); }, 15000);
document.addEventListener('visibilitychange', () => { if (document.hidden) flushWatch(true); });
window.addEventListener('pagehide', () => flushWatch(true));

function mergeLocalRanges(ranges) {
  const merged = [];
  ranges.slice().sort((a, b) => a[0] - b[0]).forEach(([s, e]) => {
    const last = merged[merged.length - 1];
    if (last && s <= last[1] + 1) last[1] = Math.max(last[1], e);
    else merged.push([s, e]);
  });
  return merged;
}

// keepalive: request vẫn được gửi đi khi học viên đóng tab / chuyển trang
async function flushWatch(keepalive = false) {
  const w = _watch;
  if (!w || !w.dirty) return;
  w.ranges = mergeLocalRanges(w.ranges);
  const openSeg = w.segStart !== null && w.lastTime > w.segStart ? [[w.segStart, w.lastTime]] : [];
  const ranges  = mergeLocalRanges(w.ranges.concat(openSeg));
  if (!ranges.length) return;
  w.dirty = false;
  const position = Math.floor(w.lastTime);
  try {
    const res = await fetch('/api/user/lectures/' + w.lectureId + '/progress', {
      method: 'POST', credentials: 'include', keepalive,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ranges, position, duration: Math.round(video.duration) || null }),
    });
    const json = await res.json();
    if (!json.success) return;
    const d    = json.data;
    const prev = _progress[w.lectureId] || {};
    _progress[w.lectureId] = {
      ...prev, completed: d.completed ? 1 : 0, watched_seconds: d.watched_seconds,
      watched_percent: d.watched_percent, last_position: position,
    };
    if (d.progress_percent !== null) setCourseProgress(d.progress_percent);
    const cur = _lectures[_currentIdx];
    if (cur?.id == w.lectureId) updateWatchUI(cur);
    if (d.completed && !prev.completed) {
      refreshSidebar();
      if (cur?.id == w.lectureId) {
        renderLectureResources(cur);
        const hasTest = _tests.some(t => t.lecture_id == cur.id);
        showToast(hasTest ? 'Bạn đã xem đủ video, giờ có thể làm bài kiểm tra!' : 'Bạn đã hoàn thành bài giảng này!', 'success');
        EngProSound.celebrate();
      }
    }
  } catch {
    w.dirty = true; // lỗi mạng → lần sau gửi lại
  }
}

function updateWatchUI(l) {
  const box = document.getElementById('watch-progress');
  if (!l.video_path) { box.classList.add('hidden'); return; }
  const p   = _progress[l.id] || {};
  const pct = p.watched_percent ?? (l.video_duration ? Math.min(100, Math.round((p.watched_seconds || 0) / l.video_duration * 100)) : 0);
  const hasTest = _tests.some(t => t.lecture_id == l.id);
  box.classList.remove('hidden');
  document.getElementById('watch-label').textContent = `Đã xem ${pct}% video`;
  document.getElementById('watch-bar').style.width = pct + '%';
  document.getElementById('watch-threshold').style.left = _videoCompletePercent + '%';
  document.getElementById('watch-hint').textContent = p.completed
    ? 'Đã xem đủ video'
    : `Xem tối thiểu ${_videoCompletePercent}% để ${hasTest ? 'mở bài kiểm tra' : 'hoàn thành bài'}`;
}

// ── Trợ lý AI của bài giảng ───────────────────────────────
let _askLectureId = null;
let _askBusy = false;

function openAiAsk(lectureId) {
  _askLectureId = lectureId;
  const lecture = _lectures.find(l => l.id == lectureId);
  document.getElementById('ai-ask-lecture').textContent = lecture ? lecture.title : '';
  document.getElementById('ai-ask-input').value = '';
  document.getElementById('ai-ask-result').innerHTML = '';
  document.getElementById('ai-ask-remaining').textContent = '';
  document.getElementById('modal-ai-ask').classList.remove('hidden');
  document.getElementById('ai-ask-input').focus();
}

function closeAiAsk() {
  document.getElementById('modal-ai-ask').classList.add('hidden');
}

document.getElementById('modal-ai-ask').addEventListener('click', e => {
  if (e.target.id === 'modal-ai-ask') closeAiAsk();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !document.getElementById('modal-ai-ask').classList.contains('hidden')) closeAiAsk();
});
document.getElementById('ai-ask-send').addEventListener('click', askAi);
document.getElementById('ai-ask-input').addEventListener('keydown', e => {
  if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) askAi();
});

async function askAi() {
  if (_askBusy) return;
  const input = document.getElementById('ai-ask-input');
  const question = input.value.trim();
  const box = document.getElementById('ai-ask-result');
  if (question.length < 5) {
    box.innerHTML = '<p class="text-sm text-error bg-red-50 rounded-xl px-3 py-2">Bạn viết câu hỏi dài hơn một chút nhé.</p>';
    input.focus();
    return;
  }
  _askBusy = true;
  document.getElementById('ai-ask-send').disabled = true;
  box.innerHTML = `
    <p class="flex items-center gap-2 text-sm text-on-surface-variant">
      <span class="material-symbols-outlined text-base animate-spin" aria-hidden="true">progress_activity</span>Trợ lý đang trả lời...
    </p>`;
  try {
    const json = await (await fetch(`/api/ai/lectures/${_askLectureId}/ask`, {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    })).json();
    if (!json.success) throw new Error(json.message);
    renderAiAnswer(json.data, question);
  } catch (e) {
    box.innerHTML = `<p class="text-sm text-error bg-red-50 rounded-xl px-3 py-2">${esc(e.message || 'Không kết nối được trợ lý AI')}</p>`;
  } finally {
    _askBusy = false;
    document.getElementById('ai-ask-send').disabled = false;
  }
}

function renderAiAnswer(data, question) {
  document.getElementById('ai-ask-remaining').textContent =
    data.remaining_today === null || data.remaining_today === undefined ? '' : `Còn ${data.remaining_today} lượt hỏi hôm nay`;
  document.getElementById('ai-ask-result').innerHTML = `
    ${question ? `<p class="text-sm font-semibold text-on-surface mb-2">${esc(question)}</p>` : ''}
    ${data.guided ? `
      <p class="flex items-start gap-2 mb-2 text-xs bg-amber-50 border border-amber-200 text-amber-900 rounded-xl px-3 py-2">
        <span class="material-symbols-outlined text-base shrink-0" aria-hidden="true">gpp_maybe</span>
        ${data.guard_reason === 'do_work'
          ? 'Trợ lý không viết bài thay bạn, dưới đây là cách tự làm.'
          : 'Câu này thuộc bài kiểm tra nên trợ lý không đưa đáp án, chỉ hướng dẫn cách làm. Nộp bài xong, vào Kết quả học tập bấm nút giải thích để biết vì sao sai.'}
      </p>` : ''}
    <div class="rounded-2xl border border-secondary/30 bg-blue-50/40 p-4">
      <p class="text-sm leading-relaxed text-on-surface whitespace-pre-line">${esc(data.answer)}</p>
      ${data.key_points.length ? `
        <ul class="mt-3 space-y-1.5">
          ${data.key_points.map(t => `
            <li class="flex gap-2 text-sm text-on-surface">
              <span class="material-symbols-outlined text-base text-secondary shrink-0" aria-hidden="true">check_circle</span>${esc(t)}
            </li>`).join('')}
        </ul>` : ''}
      ${data.used_materials ? `
        <p class="mt-3 flex items-center gap-1.5 text-xs text-on-surface-variant">
          <span class="material-symbols-outlined text-sm text-secondary" aria-hidden="true">description</span>
          Có tham khảo ${data.used_materials} tài liệu của bài học
        </p>` : ''}
      ${data.example ? `
        <p class="mt-3 text-sm bg-white border border-outline-variant/40 rounded-xl px-3 py-2">
          <span class="block text-[11px] font-bold text-on-surface-variant uppercase tracking-wider mb-0.5">Ví dụ</span>${esc(data.example)}
        </p>` : ''}
    </div>
    ${data.ask_teacher ? `
      <div class="mt-3 flex flex-wrap items-center gap-2 bg-amber-50 border border-amber-200 rounded-xl px-3 py-2.5">
        <p class="text-xs text-amber-900 flex-1 min-w-[12rem]">Câu này phụ thuộc nội dung video hoặc tài liệu, giảng viên trả lời sẽ chính xác hơn.</p>
        <button type="button" onclick="sendToTeacher(this.dataset.q)" data-q="${esc(question)}"
          class="px-3 py-1.5 bg-primary text-white text-xs font-semibold rounded-xl hover:opacity-90">Hỏi giảng viên</button>
      </div>` : ''}`;
}

// Chuyển câu hỏi xuống ô hỏi đáp của giảng viên, học viên chỉ cần bấm gửi
function sendToTeacher(question) {
  closeAiAsk();
  const box = document.getElementById('qa-ask-' + _askLectureId);
  if (!box) return;
  box.value = question;
  box.dispatchEvent(new Event('input'));
  box.scrollIntoView({ behavior: 'smooth', block: 'center' });
  box.focus();
}

// ── Hỏi đáp bài giảng ─────────────────────────────────────
let _qa = null;
function mountLectureQa(l) {
  const video = document.getElementById('lecture-video');
  _qa = EngProQA.mount(document.getElementById('lecture-qa'), {
    lectureId: l.id,
    load: () => fetch('/api/lectures/' + l.id + '/questions', { credentials: 'include' }).then(r => r.json()),
    video: l.video_path ? {
      currentTime: () => video.currentTime || 0,
      seek: sec => {
        video.currentTime = sec;
        video.scrollIntoView({ behavior: 'smooth', block: 'center' });
        video.play().catch(() => {});
      },
    } : null,
    emptyText: 'Chưa có câu hỏi nào cho bài giảng này. Bạn có thể là người hỏi đầu tiên.',
    onChange: items => { document.getElementById('qa-count').textContent = items.length ? `(${items.length})` : ''; },
  });
  // Mở từ thông báo: course-learn.html?id=..&lecture=..#qa-12
  const match = location.hash.match(/^#qa-(\d+)$/);
  if (match && String(l.id) === String(LECTURE_ID)) _qa.focus(match[1]);
}

function goPrev() { selectLecture(_currentIdx - 1); }
function goNext() {
  const cur     = _lectures[_currentIdx];
  const curTest = _tests.find(t => t.lecture_id == cur.id);
  if (curTest && !_passedTestIds.has(curTest.id)) {
    showToast(`Cần hoàn thành bài kiểm tra "${curTest.title}" để tiếp tục`, 'error');
    return;
  }
  selectLecture(_currentIdx + 1);
}

if (_lectures.length) selectLecture(firstLecture());
