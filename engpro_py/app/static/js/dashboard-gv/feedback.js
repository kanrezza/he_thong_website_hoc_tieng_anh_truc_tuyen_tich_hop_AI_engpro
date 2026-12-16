// ── GV Feedback ───────────────────────────────────────────
let _editFeedbackId = null;
let _allFeedback = [];

async function openFeedbackModal(data = null) {
  _editFeedbackId = data ? data.id : null;
  document.getElementById('fb-modal-title').textContent = data ? 'Sửa nhận xét' : 'Thêm nhận xét';
  document.getElementById('fb-err').classList.add('hidden');

  // Sync danh sách khóa học từ select đã có
  await loadGVCoursesForSelects();
  const courseSel  = document.getElementById('fb-course-select');
  courseSel.innerHTML = document.getElementById('lecture-course-select')?.innerHTML || '<option value="">--</option>';

  const lectureSel = document.getElementById('fb-lecture-select');
  const studentSel = document.getElementById('fb-student-select');
  lectureSel.innerHTML = '<option value="">-- Chọn khóa học trước --</option>';
  studentSel.innerHTML = '<option value="">-- Chọn bài giảng trước --</option>';

  if (data) {
    courseSel.value = data.course_id;
    courseSel.disabled = true;
    await onFbCourseChange();
    lectureSel.value = data.lecture_id;
    lectureSel.disabled = true;
    await loadFeedbackStudents();
    studentSel.value = data.student_id;
    studentSel.disabled = true;
    document.getElementById('fb-content').value = data.content;
  } else {
    courseSel.disabled  = false;
    lectureSel.disabled = false;
    studentSel.disabled = false;
    document.getElementById('fb-content').value = '';
  }
}

async function onFbCourseChange() {
  const courseId   = document.getElementById('fb-course-select').value;
  const lectureSel = document.getElementById('fb-lecture-select');
  lectureSel.innerHTML = '<option value="">-- Chọn khóa học trước --</option>';
  if (!courseId) { await loadFeedbackStudents(); return; }
  // Load bài giảng và học sinh song song
  lectureSel.innerHTML = '<option value="">Đang tải...</option>';
  const [lectureRes] = await Promise.all([
    fetch('/api/gv/courses/' + courseId + '/lectures', { credentials: 'include' }),
    loadFeedbackStudents(),
  ]);
  try {
    const json = await lectureRes.json();
    if (!json.success || !json.data.length) { lectureSel.innerHTML = '<option value="">-- Chưa có bài giảng --</option>'; return; }
    lectureSel.innerHTML = json.data.map(l => `<option value="${l.id}">${esc(l.title)}</option>`).join('');
  } catch { lectureSel.innerHTML = '<option value="">Lỗi tải dữ liệu</option>'; }
}

async function loadFeedbackStudents() {
  const courseId   = document.getElementById('fb-course-select').value;
  const studentSel = document.getElementById('fb-student-select');
  if (!courseId) { studentSel.innerHTML = '<option value="">-- Chọn bài giảng trước --</option>'; return; }
  studentSel.innerHTML = '<option value="">Đang tải...</option>';
  try {
    const res  = await fetch('/api/gv/students?course_id=' + courseId, { credentials: 'include' });
    const json = await res.json();
    if (!json.success || !json.data.length) {
      studentSel.innerHTML = '<option value="">-- Chưa có học sinh nào --</option>'; return;
    }
    // De-duplicate theo student id (1 học sinh có thể xuất hiện nhiều lần)
    const seen = new Set();
    const unique = json.data.filter(s => { if (seen.has(s.id)) return false; seen.add(s.id); return true; });
    studentSel.innerHTML = unique.map(s => `<option value="${s.id}">${esc(s.name)} – ${esc(s.email)}</option>`).join('');
  } catch { studentSel.innerHTML = '<option value="">Lỗi tải dữ liệu</option>'; }
}

async function submitGVFeedback() {
  const courseId  = document.getElementById('fb-course-select').value;
  const lectureId = document.getElementById('fb-lecture-select').value;
  const studentId = document.getElementById('fb-student-select').value;
  const content   = document.getElementById('fb-content').value.trim();
  const errEl     = document.getElementById('fb-err');

  if (!content)   { errEl.textContent = 'Vui lòng nhập nội dung nhận xét.'; errEl.classList.remove('hidden'); return; }
  if (!_editFeedbackId) {
    if (!courseId)  { errEl.textContent = 'Vui lòng chọn khóa học.';  errEl.classList.remove('hidden'); return; }
    if (!lectureId) { errEl.textContent = 'Vui lòng chọn bài giảng.'; errEl.classList.remove('hidden'); return; }
    if (!studentId) { errEl.textContent = 'Vui lòng chọn học sinh.';  errEl.classList.remove('hidden'); return; }
  }
  errEl.classList.add('hidden');

  const btn = document.getElementById('btn-submit-feedback');
  btn.disabled = true; btn.textContent = 'Đang lưu...';
  try {
    let res;
    if (_editFeedbackId) {
      res = await fetch('/api/gv/feedback/' + _editFeedbackId, {
        method: 'PUT', credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content }),
      });
    } else {
      res = await fetch('/api/gv/feedback', {
        method: 'POST', credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ student_id: studentId, course_id: courseId, lecture_id: lectureId, content }),
      });
    }
    const json = await res.json();
    if (!json.success) { errEl.textContent = json.message || 'Thất bại.'; errEl.classList.remove('hidden'); return; }
    closeModal('modal-feedback');
    showToast(_editFeedbackId ? 'Đã cập nhật nhận xét' : 'Đã thêm nhận xét', 'success');
    loadGVFeedback();
  } catch { errEl.textContent = 'Không thể kết nối server.'; errEl.classList.remove('hidden'); }
  finally { btn.disabled = false; btn.textContent = 'Lưu nhận xét'; }
}

async function loadGVFeedback() {
  const el = document.getElementById('feedback-list');
  el.innerHTML = '<p class="text-sm text-on-surface-variant text-center py-8">Đang tải...</p>';
  try {
    const res  = await fetch('/api/gv/feedback', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _allFeedback = json.data;

    // Populate course filter dropdown
    const courseSel = document.getElementById('fb-filter-course');
    const seen = new Set();
    courseSel.innerHTML = '<option value="">Tất cả khóa học</option>';
    _allFeedback.forEach(f => {
      if (!seen.has(f.course_id)) {
        seen.add(f.course_id);
        courseSel.innerHTML += `<option value="${f.course_id}">${esc(f.course_title)}</option>`;
      }
    });

    renderGVFeedback(_allFeedback);
  } catch { el.innerHTML = '<p class="text-sm text-error text-center py-8">Không thể tải dữ liệu</p>'; }
}

function filterGVFeedback() {
  const q   = (document.getElementById('fb-search-name').value || '').toLowerCase().trim();
  const cid = document.getElementById('fb-filter-course').value;
  const filtered = _allFeedback.filter(f =>
    (!q  || (f.student_name || '').toLowerCase().includes(q) || (f.student_email || '').toLowerCase().includes(q)) &&
    (!cid || String(f.course_id) === cid)
  );
  renderGVFeedback(filtered);
}

function renderGVFeedback(list) {
  const el = document.getElementById('feedback-list');
  if (!list.length) {
    el.innerHTML = `
      <div class="bg-white rounded-2xl border border-outline-variant/40 p-12 flex flex-col items-center justify-center text-center">
        <p class="font-semibold text-on-surface mb-1">${_allFeedback.length ? 'Không tìm thấy kết quả' : 'Chưa có nhận xét nào'}</p>
        <p class="text-sm text-on-surface-variant max-w-sm">${_allFeedback.length ? 'Thử thay đổi bộ lọc tìm kiếm.' : 'Nhấn "Thêm nhận xét" để viết đánh giá cho học sinh theo từng bài giảng.'}</p>
      </div>`;
    return;
  }
  el.innerHTML = '<div class="space-y-3">' + list.map(f => {
    const date = new Date(f.updated_at).toLocaleDateString('vi-VN', { day:'2-digit', month:'2-digit', year:'numeric' });
    return `
    <div class="bg-white rounded-2xl border border-outline-variant/40 p-4">
      <div class="flex items-start justify-between gap-3">
        <div class="flex-grow min-w-0">
          <div class="flex items-center gap-2 flex-wrap mb-1">
            <p class="font-semibold text-on-surface text-sm">${esc(f.student_name)}</p>
            <span class="text-xs text-on-surface-variant">${esc(f.student_email)}</span>
            <span class="text-xs text-on-surface-variant">·</span>
            <span class="text-xs text-on-surface-variant">${date}</span>
          </div>
          <div class="flex items-center gap-2 flex-wrap mb-2">
            <span class="text-xs font-medium text-secondary bg-secondary/10 px-2 py-0.5 rounded-full">${esc(f.course_title)}</span>
            <span class="text-xs text-on-surface-variant">Bài: <span class="font-medium text-on-surface">${esc(f.lecture_title)}</span></span>
          </div>
          <p class="text-sm text-on-surface leading-relaxed whitespace-pre-line border-l-2 border-secondary/30 pl-3">${esc(f.content)}</p>
        </div>
        <div class="flex gap-2 shrink-0">
          <button onclick="openModal('modal-feedback', JSON.parse(this.dataset.feedback))" data-feedback="${esc(JSON.stringify(f))}" class="text-xs text-secondary hover:underline">Sửa</button>
          <button onclick="deleteGVFeedback(${f.id})" class="text-xs text-error hover:underline">Xóa</button>
        </div>
      </div>
    </div>`;
  }).join('') + '</div>';
}

async function deleteGVFeedback(id) {
  if (!confirm('Xóa nhận xét này?')) return;
  try {
    await fetch('/api/gv/feedback/' + id, { method: 'DELETE', credentials: 'include' });
    loadGVFeedback();
  } catch {}
}
