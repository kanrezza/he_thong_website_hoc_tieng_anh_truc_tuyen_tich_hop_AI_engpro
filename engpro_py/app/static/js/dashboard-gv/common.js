// Cascade: sau khi chọn khóa học → load danh sách bài giảng
async function loadLectureOptions(prefix) {
  const courseId = document.getElementById(prefix + '-course-select').value;
  const sel = document.getElementById(prefix + '-lecture-select');
  if (!sel) return;
  if (!courseId) { sel.innerHTML = '<option value="">-- Chọn khóa học trước --</option>'; return; }
  sel.innerHTML = '<option value="">Đang tải...</option>';
  try {
    const res  = await fetch('/api/gv/courses/' + courseId + '/lectures', { credentials: 'include' });
    const json = await res.json();
    if (!json.success || !json.data.length) {
      sel.innerHTML = '<option value="">-- Chưa có bài giảng --</option>';
      return;
    }
    sel.innerHTML = json.data.map(l => `<option value="${l.id}">${esc(l.title)}</option>`).join('');
  } catch { sel.innerHTML = '<option value="">Lỗi tải bài giảng</option>'; }
}

// Populate khóa học của GV vào các select trong modal bài giảng / tài liệu / bài kiểm tra
async function loadGVCoursesForSelects() {
  try {
    const res  = await fetch('/api/gv/courses', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const opts = '<option value="">-- Chọn khóa học --</option>'
      + json.data.filter(c => c.status !== 'pending')
          .map(c => `<option value="${c.id}">${esc(c.title)}${c.status === 'draft' ? ' (bản nháp)' : ''}</option>`).join('');
    ['lecture-course-select','test-course-select','material-course-select'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.innerHTML = opts;
    });
  } catch {}
}

let _selectsLoading = Promise.resolve();
function openModal(id, data = null) {
  document.getElementById(id).classList.remove('hidden');
  if (id === 'modal-course') loadCategoryOptions();
  if (['modal-lecture','modal-material','modal-test'].includes(id)) _selectsLoading = loadGVCoursesForSelects();
  if (id === 'modal-feedback') openFeedbackModal(data);
}

function showToast(msg, type = 'success') {
  const t = document.getElementById('toast');
  const colors = { success: 'bg-green-600', error: 'bg-error', info: 'bg-secondary', warning: 'bg-amber-500' };
  const icons  = { success: 'check_circle', error: 'error', info: 'info', warning: 'warning' };
  t.className = `fixed bottom-6 right-6 z-[100] flex items-center gap-3 px-5 py-3.5 rounded-2xl shadow-lg text-sm font-semibold text-white min-w-[240px] ${colors[type] || colors.success}`;
  t.innerHTML = `<span class="material-symbols-outlined text-base">${icons[type] || icons.success}</span>${esc(msg)}`;
  t.classList.remove('hidden');
  setTimeout(() => t.classList.add('hidden'), 3000);
}

// ── GV Lectures / Materials / Tests ──────────────────────
let _allLectures = [], _allMaterials = [], _allTests = [];
