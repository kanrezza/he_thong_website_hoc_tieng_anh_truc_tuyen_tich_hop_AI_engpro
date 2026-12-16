// ── Admin Tests (test thử / luyện đề) ────────────────────
const AT_LABELS = { test_thu: 'Test thử', luyen_de: 'Luyện đề' };
const AT_STATUS = {
  active: '<span class="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-semibold">Công khai</span>',
  draft:  '<span class="px-2 py-0.5 bg-gray-100 text-gray-600 rounded-full text-xs font-semibold">Nháp</span>',
};
function openAdminTestStats(id, title) {
  EngProTestStats.open({ url: '/api/admin/admin-tests/' + id + '/stats', title });
}

async function loadAdminTests(type) {
  const isLuyen  = type === 'luyen_de';
  const tbodyId  = isLuyen ? 'luyen-de-tbody'  : 'test-thu-tbody';
  const countId  = isLuyen ? 'luyen-de-count'  : 'test-thu-count';
  const tbody    = document.getElementById(tbodyId);
  const countEl  = document.getElementById(countId);
  tbody.innerHTML = `<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>`;
  try {
    const res  = await fetch('/api/admin/admin-tests?type=' + type, { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const list = json.data;
    if (countEl) countEl.textContent = list.length + ' bài';
    if (!list.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-on-surface-variant">Chưa có bài nào. Nhấn "Thêm" để tạo mới.</td></tr>`;
      return;
    }
    tbody.innerHTML = list.map(t => `
      <tr class="hover:bg-surface-low/50 transition-colors">
        <td class="px-5 py-3.5 font-semibold text-on-surface">${esc(t.title)}</td>
        <td class="px-4 py-3.5 text-sm text-on-surface-variant">${esc(t.category_name || '—')}</td>
        <td class="px-4 py-3.5 text-sm text-on-surface-variant">${t.duration_minutes > 0 ? t.duration_minutes + ' phút' : 'Không giới hạn'}<span class="block text-xs">${t.max_attempts > 0 ? t.max_attempts + ' lượt' : 'Không giới hạn lượt'}</span></td>
        <td class="px-4 py-3.5 text-sm ${t.question_count ? 'text-on-surface-variant' : 'text-error font-semibold'}">${t.question_count} câu · đạt ${t.pass_percent}%
          ${t.question_count ? '' : '<span class="block text-xs font-normal">Chưa có câu hỏi nên học viên chưa thấy đề</span>'}</td>
        <td class="px-4 py-3.5 text-sm text-on-surface-variant">${t.attempt_count ? `${t.attempt_count} lượt · ${t.taker_count} học viên<span class="block text-xs">điểm TB ${Math.round(t.avg_score)}%</span>` : '—'}</td>
        <td class="px-4 py-3.5">${AT_STATUS[t.status] || esc(t.status)}</td>
        <td class="px-4 py-3.5 flex flex-wrap items-center gap-3">
          <button onclick="openAdminQModal(${t.id}, this.dataset.title)" data-title="${esc(t.title)}"
            class="text-xs text-secondary font-semibold hover:underline">Câu hỏi</button>
          <button onclick="openAdminTestStats(${t.id}, this.dataset.title)" data-title="${esc(t.title)}"
            class="text-xs text-secondary hover:underline">Thống kê</button>
          <button onclick="editAdminTest(JSON.parse(this.dataset.test))" data-test="${esc(JSON.stringify(t))}"
            class="text-xs text-on-surface-variant hover:underline">Sửa</button>
          <button onclick="deleteAdminTest(${t.id},'${type}')"
            class="text-xs text-error hover:underline">Xóa</button>
        </td>
      </tr>`).join('');
  } catch { tbody.innerHTML = `<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-error">Không thể tải dữ liệu</td></tr>`; }
}

async function openAdminTestModal(type, data = null) {
  // Load categories vào select
  try {
    const res  = await fetch('/api/admin/categories', { credentials: 'include' });
    const json = await res.json();
    const sel  = document.getElementById('at-category');
    sel.innerHTML = '<option value="">-- Tất cả danh mục --</option>'
      + (json.data || []).map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join('');
  } catch {}

  document.getElementById('admin-test-modal-title').textContent = data
    ? 'Sửa ' + (AT_LABELS[type] || type)
    : 'Thêm ' + (AT_LABELS[type] || type);
  document.getElementById('admin-test-id').value    = data ? data.id    : '';
  document.getElementById('admin-test-type').value  = data ? data.type  : type;
  document.getElementById('at-title').value         = data ? data.title : '';
  document.getElementById('at-category').value      = data ? (data.category_id || '') : '';
  document.getElementById('at-status').value        = data ? data.status : 'active';
  document.getElementById('at-skill').value         = data ? (data.skill || '') : '';
  document.getElementById('at-difficulty').value    = data ? (data.difficulty || '') : '';
  document.getElementById('at-duration').value      = data ? data.duration_minutes : (type === 'luyen_de' ? 120 : 30);
  document.getElementById('at-num-q').value         = data ? data.num_questions    : (type === 'luyen_de' ? 60 : 20);
  document.getElementById('at-pass').value          = data ? data.pass_percent     : 60;
  document.getElementById('at-max-attempts').value  = data ? data.max_attempts     : (type === 'luyen_de' ? 0 : 1);
  document.getElementById('at-shuffle-q').checked   = data ? !!data.shuffle_questions : false;
  document.getElementById('at-shuffle-o').checked   = data ? !!data.shuffle_options   : false;
  document.getElementById('at-desc').value          = data ? (data.description || '') : '';
  document.getElementById('at-err').classList.add('hidden');
  openModal('modal-admin-test');
}

function editAdminTest(data) { openAdminTestModal(data.type, data); }

async function saveAdminTest() {
  const id         = document.getElementById('admin-test-id').value;
  const type       = document.getElementById('admin-test-type').value;
  const title      = document.getElementById('at-title').value.trim();
  const catId      = document.getElementById('at-category').value;
  const status     = document.getElementById('at-status').value;
  const skill      = document.getElementById('at-skill').value;
  const difficulty = document.getElementById('at-difficulty').value;
  const dur        = document.getElementById('at-duration').value;
  const numQ       = document.getElementById('at-num-q').value;
  const pass       = document.getElementById('at-pass').value;
  const desc       = document.getElementById('at-desc').value.trim();
  const errEl      = document.getElementById('at-err');

  if (!title) { errEl.textContent = 'Vui lòng nhập tên bài.'; errEl.classList.remove('hidden'); return; }
  errEl.classList.add('hidden');

  const btn = document.getElementById('btn-save-admin-test');
  btn.disabled = true; btn.textContent = 'Đang lưu...';

  const body = { title, type, category_id: catId||null, skill: skill||null, difficulty: difficulty||null, description: desc, duration_minutes: dur, num_questions: numQ, pass_percent: pass, status,
                 max_attempts: document.getElementById('at-max-attempts').value,
                 shuffle_questions: document.getElementById('at-shuffle-q').checked,
                 shuffle_options: document.getElementById('at-shuffle-o').checked };
  try {
    const res  = await fetch(id ? '/api/admin/admin-tests/' + id : '/api/admin/admin-tests', {
      method: id ? 'PUT' : 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const json = await res.json();
    if (!json.success) { errEl.textContent = json.message || 'Thất bại.'; errEl.classList.remove('hidden'); return; }
    closeModal('modal-admin-test');
    loadAdminTests(type);
  } catch { errEl.textContent = 'Không thể kết nối server.'; errEl.classList.remove('hidden'); }
  finally { btn.disabled = false; btn.textContent = 'Lưu'; }
}

async function deleteAdminTest(id, type) {
  if (!confirm('Xóa bài này?')) return;
  try {
    await fetch('/api/admin/admin-tests/' + id, { method: 'DELETE', credentials: 'include' });
    loadAdminTests(type);
  } catch {}
}

// ── Soạn đề (Admin): phần nghe, phần đọc, câu hỏi — xem js/test-editor.js ──
let _aqTestId = null;

function openAdminQModal(testId, testTitle) {
  _aqTestId = testId;
  document.getElementById('aqmodal-title').textContent = testTitle;
  document.getElementById('modal-admin-questions').classList.remove('hidden');
  TestEditor.open({
    base:     '/api/admin/admin-tests/' + testId,
    listEl:   document.getElementById('aqmodal-list'),
    formEl:   document.getElementById('aqmodal-form'),
    countEl:  document.getElementById('aqmodal-count'),
    toast:    showToast,
    onChange: () => { loadAdminTests('test_thu'); loadAdminTests('luyen_de'); },
  });
}

function closeAdminQModal() {
  if (TestEditor.close()) closeModal('modal-admin-questions');
}

async function clearAdminQuestions() {
  if (!confirm('Xóa toàn bộ phần nghe, phần đọc và câu hỏi của đề này?')) return;
  try {
    await fetch('/api/admin/admin-tests/' + _aqTestId + '/questions', { method: 'DELETE', credentials: 'include' });
    await TestEditor.reload();
  } catch {}
}
