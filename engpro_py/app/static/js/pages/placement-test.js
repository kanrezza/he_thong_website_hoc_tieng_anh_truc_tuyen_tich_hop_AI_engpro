// Câu hỏi lấy từ server, không kèm đáp án. Nộp bài thì server chấm, gợi ý khóa học và lưu kết quả.
const PENDING_KEY = 'engpro_placement_pending'; // bài làm lúc chưa đăng nhập, lưu lại sau khi đăng nhập
let selectedExam = '';
let examData = null;   // { label, questions: [{ id, cat, text, opts }] }
let currentQ = 0;
let answers = {};      // { "ielts-1": 1 }

const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const show = id => ['screen-intro', 'screen-test', 'screen-result'].forEach(s => document.getElementById(s).classList.toggle('hidden', s !== id));

function selectExam(exam) {
  selectedExam = exam;
  document.querySelectorAll('.exam-btn').forEach(b => {
    b.classList.remove('border-primary', 'border-accent', 'border-secondary', 'bg-blue-50', 'bg-orange-50');
    b.classList.add('border-outline-variant');
  });
  const colorMap = { ielts: 'border-primary bg-blue-50', toefl: 'border-accent bg-orange-50', toeic: 'border-secondary bg-blue-50' };
  const btn = document.getElementById(`btn-${exam}`);
  btn.classList.remove('border-outline-variant');
  colorMap[exam].split(' ').forEach(c => btn.classList.add(c));
  document.getElementById('start-btn').disabled = false;
  document.getElementById('select-hint').classList.add('invisible');
}

async function startPlacementTest() {
  const btn = document.getElementById('start-btn');
  const errEl = document.getElementById('start-error');
  btn.disabled = true;
  document.getElementById('start-label').textContent = 'Đang tải câu hỏi...';
  errEl.classList.add('hidden');
  try {
    const json = await (await fetch('/api/placement/' + selectedExam)).json();
    if (!json.success) throw new Error(json.message);
    examData = json.data;
    currentQ = 0;
    answers = {};
    show('screen-test');
    window.scrollTo(0, 0);
    renderQuestion();
  } catch (e) {
    errEl.textContent = e.message || 'Không tải được câu hỏi, vui lòng thử lại';
    errEl.classList.remove('hidden');
  } finally {
    btn.disabled = false;
    document.getElementById('start-label').textContent = 'Bắt đầu bài test xếp loại';
  }
}

function renderQuestion() {
  const qs = examData.questions;
  const q = qs[currentQ];
  const total = qs.length;
  const pct = Math.round((Object.keys(answers).length / total) * 100);

  document.getElementById('test-label').textContent = `${examData.label} · Câu ${currentQ + 1} / ${total}`;
  document.getElementById('progress-pct').textContent = `Đã trả lời ${Object.keys(answers).length}/${total}`;
  document.getElementById('progress-bar').style.width = pct + '%';
  document.getElementById('q-counter').textContent = `${currentQ + 1} / ${total}`;
  document.getElementById('q-category').textContent = q.cat;
  document.getElementById('q-text').textContent = q.text;

  const opts = document.getElementById('q-options');
  opts.innerHTML = '';
  q.opts.forEach((opt, i) => {
    const selected = answers[q.id] === i;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.onclick = () => selectAnswer(i);
    btn.className = `w-full text-left px-4 py-3 rounded-lg border text-sm transition-all ${selected ? 'border-secondary bg-secondary/10 text-secondary font-semibold' : 'border-outline-variant hover:border-secondary hover:bg-surface-low'}`;
    btn.innerHTML = `<span class="inline-flex items-center justify-center w-6 h-6 rounded-full border mr-3 text-xs font-bold ${selected ? 'bg-secondary text-white border-secondary' : 'border-outline-variant text-on-surface-variant'}">${String.fromCharCode(65 + i)}</span>${esc(opt)}`;
    opts.appendChild(btn);
  });

  document.getElementById('btn-prev').disabled = currentQ === 0;
  const isLast = currentQ === total - 1;
  const nextBtn = document.getElementById('btn-next');
  nextBtn.textContent = isLast ? 'Nộp bài ✓' : 'Câu tiếp →';
  nextBtn.className = `px-5 py-2.5 font-semibold rounded-lg hover:opacity-90 transition-opacity text-sm disabled:opacity-50 ${isLast ? 'bg-accent text-white' : 'bg-primary text-white'}`;
}

function selectAnswer(i) {
  answers[examData.questions[currentQ].id] = i;
  renderQuestion();
}

function nextQuestion() {
  const qs = examData.questions;
  if (currentQ < qs.length - 1) { currentQ++; renderQuestion(); return; }
  const missing = qs.length - Object.keys(answers).length;
  if (missing && !confirm(`Bạn còn ${missing} câu chưa trả lời, các câu này sẽ tính là sai. Nộp bài?`)) return;
  submitTest(selectedExam, answers);
}

function prevQuestion() {
  if (currentQ > 0) { currentQ--; renderQuestion(); }
}

async function submitTest(exam, chosen) {
  const nextBtn = document.getElementById('btn-next');
  nextBtn.disabled = true;
  nextBtn.textContent = 'Đang chấm...';
  try {
    const json = await (await fetch(`/api/placement/${exam}/submit`, {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers: chosen }),
    })).json();
    if (!json.success) throw new Error(json.message);
    const data = json.data;
    try {
      if (data.login_required) sessionStorage.setItem(PENDING_KEY, JSON.stringify({ exam, answers: chosen }));
      else sessionStorage.removeItem(PENDING_KEY);
    } catch {}
    showResult(data);
  } catch (e) {
    alert(e.message || 'Không nộp được bài, vui lòng thử lại');
  } finally {
    nextBtn.disabled = false;
  }
}

function showResult(r) {
  show('screen-result');
  window.scrollTo(0, 0);
  document.getElementById('result-exam-label').textContent = r.label;
  document.getElementById('result-score').textContent = `${r.correct} / ${r.total}`;
  document.getElementById('result-pct').textContent = `${r.percent}% câu đúng`;
  document.getElementById('result-band').textContent = r.band;
  document.getElementById('result-level').textContent = 'Gợi ý khóa trình độ ' + r.level.toLowerCase();
  document.getElementById('result-band-desc').textContent = r.desc;
  document.getElementById('result-course-link').href = 'courses.html?type=' + r.exam;

  document.getElementById('skill-breakdown').innerHTML = r.skills.map(s => {
    const pct = Math.round((s.correct / s.total) * 100);
    const color = pct >= 70 ? 'bg-secondary' : pct >= 50 ? 'bg-accent' : 'bg-red-400';
    return `
      <div>
        <div class="flex justify-between text-xs mb-1">
          <span class="font-medium text-on-surface">${esc(s.cat)}</span>
          <span class="text-on-surface-variant">${s.correct}/${s.total} (${pct}%)</span>
        </div>
        <div class="h-1.5 bg-surface-low rounded-full overflow-hidden">
          <div class="h-full ${color} rounded-full" style="width:${pct}%"></div>
        </div>
      </div>`;
  }).join('');

  const status = document.getElementById('save-status');
  if (r.saved) {
    status.className = 'mb-6 rounded-xl px-4 py-3 text-sm text-left flex items-center gap-3 bg-green-50 text-green-800';
    status.innerHTML = `<span class="material-symbols-outlined">check_circle</span>
      <span class="flex-grow">Kết quả đã được lưu vào Kết quả học tập.</span>
      <a href="results.html#placement" class="font-semibold underline shrink-0">Xem</a>`;
  } else if (r.login_required) {
    status.className = 'mb-6 rounded-xl px-4 py-3 text-sm text-left flex items-center gap-3 bg-amber-50 text-amber-800';
    status.innerHTML = `<span class="material-symbols-outlined">info</span>
      <span class="flex-grow">Bạn chưa đăng nhập nên kết quả chưa được lưu.</span>
      <a href="login.html?next=placement-test.html" class="font-semibold underline shrink-0">Đăng nhập để lưu kết quả</a>`;
  } else {
    status.className = 'mb-6 rounded-xl px-4 py-3 text-sm text-left flex items-center gap-3 bg-surface-low text-on-surface-variant';
    status.innerHTML = '<span class="material-symbols-outlined">info</span><span>Kết quả chỉ được lưu cho tài khoản học viên.</span>';
  }

  document.getElementById('suggest-hint').textContent = `Ưu tiên các khóa ${r.label.split(' ')[0]} trình độ ${r.level.toLowerCase()}`;
  const box = document.getElementById('course-suggestions');
  if (!r.courses.length) {
    box.innerHTML = `<p class="text-sm text-on-surface-variant text-center py-6">Hiện chưa có khóa ${esc(r.label.split(' ')[0])} nào đang mở. Hãy quay lại sau nhé.</p>`;
    return;
  }
  box.innerHTML = r.courses.map(c => {
    const price = Number(c.price) > 0 ? Number(c.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí';
    const band = c.band_from || c.band_to ? `Band ${esc(c.band_from || '?')} → ${esc(c.band_to || '?')}` : '';
    const learning = c.enroll_status === 'active' || c.enroll_status === 'completed';
    const href = learning ? `course-learn.html?id=${c.id}` : `course-detail.html?id=${c.id}`;
    return `
      <a href="${href}" class="flex items-center gap-4 p-4 rounded-xl border border-outline-variant/50 hover:border-secondary hover:bg-surface-low transition-colors">
        <span class="w-10 h-10 rounded-lg bg-blue-50 text-secondary flex items-center justify-center shrink-0">
          <span class="material-symbols-outlined">menu_book</span>
        </span>
        <span class="flex-grow min-w-0">
          <span class="flex flex-wrap items-center gap-2">
            <span class="text-sm font-bold text-primary">${esc(c.title)}</span>
            ${c.level_match ? '<span class="px-2 py-0.5 rounded-full bg-green-50 text-green-700 text-[11px] font-semibold">Hợp trình độ</span>' : ''}
          </span>
          <span class="block text-xs text-on-surface-variant mt-0.5">${esc(c.level)}${band ? ' · ' + band : ''} · ${c.lecture_count} bài giảng · ${esc(c.teacher_name)}</span>
        </span>
        <span class="text-right shrink-0">
          <span class="block text-sm font-bold ${Number(c.price) > 0 ? 'text-accent' : 'text-green-600'}">${price}</span>
          <span class="block text-xs text-secondary font-semibold">${learning ? 'Vào học' : c.enroll_status === 'pending' ? 'Chờ duyệt' : 'Xem khóa'}</span>
        </span>
      </a>`;
  }).join('');
}

function retakeTest() {
  show('screen-intro');
  selectedExam = '';
  examData = null;
  answers = {};
  currentQ = 0;
  document.getElementById('start-btn').disabled = true;
  document.getElementById('select-hint').classList.remove('invisible');
  document.querySelectorAll('.exam-btn').forEach(b => {
    b.className = 'exam-btn border-2 border-outline-variant rounded-xl p-5 text-center hover:border-primary transition-all group';
  });
  refreshParts(['last-result']).catch(() => {});   // lượt vừa làm đã là lần gần nhất
}

// Vừa đăng nhập sau khi làm bài lúc chưa đăng nhập: lưu lại kết quả đó
if (document.getElementById('screen-intro').hasAttribute('data-logged-in')) {
  let pending = null;
  try { pending = JSON.parse(sessionStorage.getItem(PENDING_KEY) || 'null'); } catch {}
  if (pending?.exam) {
    selectedExam = pending.exam;
    submitTest(pending.exam, pending.answers || {});
  }
}
