// ── Hỏi đáp bài giảng ─────────────────────────────────────
let _qaStatus = 'open';
let _gvQa = null;

function loadGVQuestions(focusId = null) {
  document.querySelectorAll('#qa-status-filter [data-status]').forEach(btn => {
    const active = btn.dataset.status === _qaStatus;
    btn.classList.toggle('bg-secondary', active);
    btn.classList.toggle('text-white', active);
    btn.classList.toggle('text-on-surface-variant', !active);
  });
  const params = new URLSearchParams();
  if (_qaStatus) params.set('status', _qaStatus);
  const courseId = document.getElementById('qa-course-filter').value;
  if (courseId) params.set('course_id', courseId);
  _gvQa = EngProQA.mount(document.getElementById('gv-qa-list'), {
    showContext: true,
    load: async () => {
      const json = await fetch('/api/gv/questions?' + params, { credentials: 'include' }).then(r => r.json());
      if (json.success) setQaCounts(json.data.counts);
      return json;
    },
    emptyText: _qaStatus === 'open' ? 'Không có câu hỏi nào đang chờ bạn trả lời.' : 'Không có câu hỏi nào.',
    onChange: () => refreshQaBadge(),
  });
  if (focusId) _gvQa.focus(focusId);
}

function setQaCounts(counts) {
  document.querySelectorAll('#qa-status-filter [data-count]').forEach(el => {
    const n = counts[el.dataset.count];
    el.textContent = n ? `(${n})` : '';
  });
  const badge = document.getElementById('qa-nav-badge');
  badge.textContent = counts.open > 99 ? '99+' : counts.open;
  badge.classList.toggle('hidden', !counts.open);
}

async function refreshQaBadge() {
  try {
    const json = await fetch('/api/gv/questions?status=open', { credentials: 'include' }).then(r => r.json());
    if (json.success) setQaCounts(json.data.counts);
  } catch {}
}

document.querySelectorAll('#qa-status-filter [data-status]').forEach(btn =>
  btn.addEventListener('click', () => { _qaStatus = btn.dataset.status; loadGVQuestions(); }));
document.getElementById('qa-course-filter').addEventListener('change', () => loadGVQuestions());

// Mở từ thông báo: dashboard-gv.html#qa-12 → mục Hỏi đáp, tất cả trạng thái, cuộn tới câu hỏi
function openQaFromHash() {
  const match = location.hash.match(/^#qa-(\d+)$/);
  if (!match) return;
  _qaStatus = '';
  document.getElementById('qa-course-filter').value = '';
  showSection('qa');
  loadGVQuestions(match[1]);
}
window.addEventListener('hashchange', openQaFromHash);
