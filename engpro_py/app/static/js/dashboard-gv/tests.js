// ── GV Tests ──────────────────────────────────────────────
async function loadGVTests() {
  const tbody = document.getElementById('test-tbody');
  tbody.innerHTML = '<tr><td colspan="5" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>';
  try {
    const res  = await fetch('/api/gv/tests', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _allTests = json.data;
    // populate filter
    const sel = document.getElementById('test-filter-course');
    const seen = new Set();
    sel.innerHTML = '<option value="">Tất cả khóa học</option>';
    _allTests.forEach(t => {
      if (t.course_id && !seen.has(t.course_id)) {
        seen.add(t.course_id);
        sel.innerHTML += `<option value="${t.course_id}">${esc(t.course_title || t.course_id)}</option>`;
      }
    });
    renderGVTests(_allTests);
  } catch { tbody.innerHTML = '<tr><td colspan="5" class="px-5 py-10 text-center text-sm text-error">Không thể tải dữ liệu</td></tr>'; }
}

function filterGVTests() {
  const cid = document.getElementById('test-filter-course').value;
  renderGVTests(cid ? _allTests.filter(t => String(t.course_id) === cid) : _allTests);
}

function renderGVTests(list) {
  const tbody  = document.getElementById('test-tbody');
  const countEl = document.getElementById('test-count-label');
  if (countEl) countEl.textContent = list.length + ' bài kiểm tra';
  if (!list.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="px-5 py-10 text-center text-sm text-on-surface-variant">Chưa có bài kiểm tra nào.</td></tr>';
    return;
  }
  tbody.innerHTML = list.map(t => `
    <tr class="hover:bg-surface-low/50 transition-colors">
      <td class="px-5 py-3.5 text-sm font-semibold text-on-surface">${esc(t.title)}</td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">${esc(t.lecture_title || t.course_title || '—')}</td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">
        ${t.duration_minutes > 0 ? t.duration_minutes + ' phút' : 'Không giới hạn'}
        <span class="block text-xs">${t.max_attempts > 0 ? t.max_attempts + ' lượt' : 'Không giới hạn lượt'}${t.shuffle_questions || t.shuffle_options ? ' · có xáo' : ''}</span>
      </td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">${t.num_questions || 0} câu · đạt ${t.pass_percent || 60}%</td>
      <td class="px-5 py-3.5 flex items-center gap-3">
        <button onclick="openGVQuestionsModal(${t.id}, this.dataset.title)" data-title="${esc(t.title)}"
          class="text-xs text-secondary hover:underline">Câu hỏi</button>
        <button onclick="openTestStats(${t.id}, this.dataset.title)" data-title="${esc(t.title)}" class="text-xs text-secondary hover:underline">Thống kê</button>
        <button onclick="openTestModal(${t.id})" class="text-xs text-on-surface-variant hover:underline">Sửa</button>
        <button onclick="deleteGVTest(${t.id})" class="text-xs text-error hover:underline">Xóa</button>
      </td>
    </tr>`).join('');
}

// Mở form bài kiểm tra: không có id là tạo mới, có id là sửa (không đổi khóa học và bài giảng)
function openTestModal(id = null) {
  const t = id ? (_allTests.find(x => x.id === id) || ceFindTest(id)) : null;
  openModal('modal-test');
  document.getElementById('test-edit-id').value = t ? t.id : '';
  document.getElementById('test-modal-title').textContent = t ? 'Sửa bài kiểm tra' : 'Tạo bài kiểm tra';
  document.getElementById('btn-submit-test').textContent = t ? 'Lưu thay đổi' : 'Tạo bài kiểm tra';
  document.getElementById('test-title').value = t ? t.title : '';
  document.getElementById('test-duration').value = t ? t.duration_minutes : 30;
  document.getElementById('test-max-attempts').value = t ? t.max_attempts : 0;
  document.getElementById('test-pass').value = t ? t.pass_percent : 60;
  document.getElementById('test-shuffle-q').checked = !!t?.shuffle_questions;
  document.getElementById('test-shuffle-o').checked = !!t?.shuffle_options;
  ['test-course-select', 'test-lecture-select'].forEach(sel => {
    document.getElementById(sel).closest('div').classList.toggle('hidden', !!t);
  });
  document.getElementById('test-err').classList.add('hidden');
}

async function submitGVTest() {
  const editId    = document.getElementById('test-edit-id').value;
  const title     = document.getElementById('test-title').value.trim();
  const courseId  = document.getElementById('test-course-select').value;
  const lectureId = document.getElementById('test-lecture-select').value;
  const errEl     = document.getElementById('test-err');
  const settings  = {
    duration_minutes: document.getElementById('test-duration').value,
    max_attempts:     document.getElementById('test-max-attempts').value,
    pass_percent:     document.getElementById('test-pass').value,
    shuffle_questions: document.getElementById('test-shuffle-q').checked,
    shuffle_options:   document.getElementById('test-shuffle-o').checked,
  };

  if (!title)     { errEl.textContent = 'Vui lòng nhập tên bài kiểm tra.'; errEl.classList.remove('hidden'); return; }
  if (!editId && !courseId)  { errEl.textContent = 'Vui lòng chọn khóa học.';         errEl.classList.remove('hidden'); return; }
  if (!editId && !lectureId) { errEl.textContent = 'Vui lòng chọn bài giảng liên kết.'; errEl.classList.remove('hidden'); return; }
  errEl.classList.add('hidden');

  const btn = document.getElementById('btn-submit-test');
  const label = btn.textContent;
  btn.disabled = true; btn.textContent = 'Đang lưu...';
  try {
    const res  = await fetch(editId ? '/api/gv/tests/' + editId : '/api/gv/tests', {
      method: editId ? 'PUT' : 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(editId ? { title, ...settings } : { course_id: courseId, lecture_id: lectureId, title, ...settings }),
    });
    const json = await res.json();
    if (!json.success) { errEl.textContent = json.message || 'Thất bại.'; errEl.classList.remove('hidden'); return; }
    closeModal('modal-test');
    document.getElementById('test-title').value = '';
    showToast(editId ? 'Đã lưu bài kiểm tra. Cài đặt mới áp dụng cho các lượt làm bắt đầu sau.' : 'Bài kiểm tra đã được tạo! Bấm "Soạn câu hỏi" để thêm câu.', 'success');
    loadGVTests();
    refreshCourseEditor();
  } catch { errEl.textContent = 'Không thể kết nối server.'; errEl.classList.remove('hidden'); }
  finally { btn.disabled = false; btn.textContent = label; }
}

async function deleteGVTest(id) {
  if (!confirm('Xóa bài kiểm tra này? Kết quả làm bài của học viên cũng bị xóa.')) return;
  try {
    const json = await (await fetch('/api/gv/tests/' + id, { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không xóa được bài kiểm tra', 'error'); return; }
    showToast('Đã xóa bài kiểm tra', 'success');
    loadGVTests();
    refreshCourseEditor();
  } catch { showToast('Không thể kết nối server.', 'error'); }
}

// Thống kê từng câu hỏi (js/test-stats.js)
function openTestStats(testId, title) {
  EngProTestStats.open({ url: '/api/gv/tests/' + testId + '/stats', title });
}

// ── Soạn đề (GV): phần nghe, phần đọc, câu hỏi — xem js/test-editor.js ──
function openGVQuestionsModal(testId, testTitle) {
  document.getElementById('qmodal-title').textContent = testTitle;
  document.getElementById('modal-questions').classList.remove('hidden');
  TestEditor.open({
    base:     '/api/gv/tests/' + testId,
    listEl:   document.getElementById('qmodal-list'),
    formEl:   document.getElementById('qmodal-form'),
    countEl:  document.getElementById('qmodal-count'),
    toast:    showToast,
    onChange: () => { loadGVTests(); refreshCourseEditor(); },
  });
}

function closeQuestionsModal() {
  if (TestEditor.close()) closeModal('modal-questions');
}
