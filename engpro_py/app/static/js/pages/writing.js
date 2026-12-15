// ── Đề tự nhập của học viên ───────────────────────────
const TASK_DEFAULTS = { ielts_task1: [150, 20], ielts_task2: [250, 40], toefl_discussion: [100, 10], toeic_opinion: [300, 30] };

function applyTaskDefaults() {
  const [words, minutes] = TASK_DEFAULTS[document.getElementById('mp-task').value];
  document.getElementById('mp-words').placeholder = `Mặc định ${words}`;
  document.getElementById('mp-minutes').placeholder = `Mặc định ${minutes}`;
}
document.getElementById('mp-task').addEventListener('change', applyTaskDefaults);
document.getElementById('modal-my-prompt').addEventListener('click', e => {
  if (e.target.id === 'modal-my-prompt') closeMyPrompt();
});

function openMyPrompt() {
  ['mp-title-input', 'mp-text', 'mp-words', 'mp-minutes'].forEach(id => { document.getElementById(id).value = ''; });
  document.getElementById('mp-error').classList.add('hidden');
  applyTaskDefaults();
  document.getElementById('modal-my-prompt').classList.remove('hidden');
  document.getElementById('mp-title-input').focus();
}
function closeMyPrompt() { document.getElementById('modal-my-prompt').classList.add('hidden'); }

async function saveMyPrompt() {
  const num = id => { const v = document.getElementById(id).value.trim(); return v === '' ? '' : Number(v); };
  const btn = document.getElementById('mp-save');
  const errorEl = document.getElementById('mp-error');
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/writing/prompts/mine', {
      method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        task_type: document.getElementById('mp-task').value,
        title: document.getElementById('mp-title-input').value,
        prompt_text: document.getElementById('mp-text').value,
        min_words: num('mp-words'),
        time_minutes: num('mp-minutes'),
      }),
    })).json();
    if (!json.success) throw new Error(json.message);
    location.href = 'writing-task.html?id=' + json.data.id;   // vào viết luôn
  } catch (e) {
    errorEl.textContent = e.message || 'Không tạo được đề';
    errorEl.classList.remove('hidden');
    btn.disabled = false;
  }
}

// ── Tìm đề và lọc theo kỳ thi ─────────────────────────────
// So khớp không phân biệt dấu và hoa thường
const plain = v => v.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
const promptCards = [...document.querySelectorAll('[data-exam-card]')].map(el => ({ el, exam: el.dataset.examCard, text: plain(el.dataset.text) }));
const searchBox = document.getElementById('prompt-search');
let examFilter = 'all';

function filterPrompts() {
  if (!promptCards.length) return;   // chưa có đề nào: giữ dòng thông báo của máy chủ
  const q = plain(searchBox.value.trim());
  let shown = 0;
  for (const c of promptCards) {
    const match = (examFilter === 'all' || c.exam === examFilter) && c.text.includes(q);
    c.el.classList.toggle('hidden', !match);
    shown += match;
  }
  document.getElementById('no-prompt').classList.toggle('hidden', shown > 0);
}
searchBox.addEventListener('input', filterPrompts);
document.getElementById('exam-tabs').addEventListener('click', e => {
  const tab = e.target.closest('[data-exam]');
  if (!tab) return;
  examFilter = tab.dataset.exam;
  document.querySelectorAll('#exam-tabs [data-exam]').forEach(t => t.setAttribute('aria-selected', String(t === tab)));
  filterPrompts();
});
filterPrompts();   // trình duyệt có thể giữ lại từ khóa cũ khi tải lại trang

// ── Bài viết của tôi: mỗi lần hiện thêm 5 dòng ────────────
const HISTORY_STEP = 5;
let historyShown = HISTORY_STEP;

function showHistory() {
  const rows = [...document.querySelectorAll('#history tr')];
  rows.forEach((row, i) => row.classList.toggle('hidden', i >= historyShown));
  const more = document.getElementById('history-more');
  const left = rows.length - historyShown;
  more.classList.toggle('hidden', rows.length <= HISTORY_STEP);
  more.textContent = left > 0 ? `Xem thêm ${Math.min(left, HISTORY_STEP)} bài` : 'Thu gọn';
}
function toggleHistory() {
  historyShown = historyShown >= document.querySelectorAll('#history tr').length ? HISTORY_STEP : historyShown + HISTORY_STEP;
  showHistory();
}
showHistory();

document.addEventListener('click', async e => {
  const btn = e.target.closest('[data-delete-prompt]');
  if (!btn || !confirm('Xóa đề này khỏi danh sách của bạn?')) return;
  try {
    const json = await (await fetch('/api/writing/prompts/mine/' + btn.dataset.deletePrompt, { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) return alert(json.message);
    await refreshParts(['history-box']);
    showHistory();
  } catch { alert('Không kết nối được máy chủ'); }
});
