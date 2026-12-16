// ── GV Students ───────────────────────────────────────────
let _allStudents = [];

async function loadGVStudents() {
  const tbody  = document.getElementById('students-tbody');
  const countEl = document.getElementById('students-count');
  tbody.innerHTML = '<tr><td colspan="5" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>';
  try {
    const res  = await fetch('/api/gv/students', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _allStudents = json.data;
    countEl.textContent = _allStudents.length + ' học sinh';

    // Populate course filter dropdown
    const sel = document.getElementById('student-course-filter');
    const seen = new Set();
    sel.innerHTML = '<option value="">Tất cả khóa học</option>';
    _allStudents.forEach(s => {
      if (!seen.has(s.course_id)) {
        seen.add(s.course_id);
        sel.innerHTML += `<option value="${s.course_id}">${esc(s.course_title)}</option>`;
      }
    });

    renderStudentRows(_allStudents);
  } catch { tbody.innerHTML = '<tr><td colspan="5" class="px-5 py-10 text-center text-sm text-error">Không thể tải dữ liệu</td></tr>'; }
}

const ENROLL_BADGE = {
  pending:   '<span class="px-2 py-0.5 bg-amber-100 text-amber-700 rounded-full text-xs font-semibold">Chờ duyệt</span>',
  active:    '<span class="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-semibold">Đang học</span>',
  completed: '<span class="px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs font-semibold">Hoàn thành</span>',
  rejected:  '<span class="px-2 py-0.5 bg-red-100 text-error rounded-full text-xs font-semibold">Từ chối</span>',
  paused:    '<span class="px-2 py-0.5 bg-gray-100 text-gray-600 rounded-full text-xs font-semibold">Tạm dừng</span>',
};

function renderStudentRows(list) {
  const tbody = document.getElementById('students-tbody');
  document.getElementById('students-count').textContent = list.length + ' học sinh';
  if (!list.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="px-5 py-12 text-center text-sm text-on-surface-variant">Chưa có học sinh nào đăng ký khóa học của bạn.</td></tr>`;
    return;
  }
  tbody.innerHTML = list.map(s => {
    const pct  = s.progress_percent || 0;
    const date = new Date(s.enrolled_at).toLocaleDateString('vi-VN');
    return `
    <tr class="student-row hover:bg-surface-low/50 transition-colors"
        data-name="${esc((s.name||'').toLowerCase())}" data-email="${esc((s.email||'').toLowerCase())}" data-course="${s.course_id}">
      <td class="px-5 py-3.5">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-full bg-secondary/15 text-secondary font-bold text-sm flex items-center justify-center shrink-0">
            ${esc((s.name || '?').charAt(0).toUpperCase())}
          </div>
          <div>
            <p class="font-semibold text-on-surface">${esc(s.name)}</p>
            <p class="text-xs text-on-surface-variant">${esc(s.email)}</p>
          </div>
        </div>
      </td>
      <td class="px-5 py-3.5 text-sm text-on-surface">${esc(s.course_title)}</td>
      <td class="px-5 py-3.5">${ENROLL_BADGE[s.enroll_status] || s.enroll_status}</td>
      <td class="px-5 py-3.5">
        <div class="flex items-center gap-2 min-w-[80px]">
          <div class="flex-grow h-1.5 bg-surface-low rounded-full overflow-hidden">
            <div class="h-full bg-secondary rounded-full" style="width:${pct}%"></div>
          </div>
          <span class="text-xs text-on-surface-variant shrink-0">${pct}%</span>
        </div>
      </td>
      <td class="px-5 py-3.5 text-sm text-on-surface-variant">${date}</td>
      <td class="px-5 py-3.5">
        ${pct === 100 && s.enroll_status === 'active'
          ? `<button onclick="gvMarkComplete(${s.id}, ${s.course_id}, this)"
               class="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-xl transition-colors whitespace-nowrap">
               Xác nhận hoàn thành
             </button>`
          : s.enroll_status === 'completed'
            ? '<span class="text-xs text-blue-600 font-semibold">Đã hoàn thành</span>'
            : ''}
      </td>
    </tr>`;
  }).join('');
}

async function gvMarkComplete(userId, courseId, btn) {
  if (!confirm('Xác nhận học viên này đã hoàn thành khóa học?')) return;
  btn.disabled = true;
  btn.textContent = 'Đang xử lý...';
  try {
    const res  = await fetch('/api/gv/enrollments/complete', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, course_id: courseId }),
    });
    const json = await res.json();
    if (json.success) {
      showToast('Đã xác nhận hoàn thành khóa học!', 'success');
      // Cập nhật local state & re-render để nút đổi sang "Đã hoàn thành"
      const student = _allStudents.find(s => s.id === userId && s.course_id === courseId);
      if (student) student.enroll_status = 'completed';
      renderStudentRows(_allStudents);
    } else {
      showToast(json.message || 'Lỗi xác nhận', 'error');
      btn.disabled = false;
      btn.textContent = 'Xác nhận hoàn thành';
    }
  } catch {
    showToast('Không thể kết nối server', 'error');
    btn.disabled = false;
    btn.textContent = 'Xác nhận hoàn thành';
  }
}

function filterStudentRows() {
  const q   = (document.getElementById('student-search').value || '').toLowerCase();
  const cid = document.getElementById('student-course-filter').value;
  const filtered = _allStudents.filter(s =>
    (!q  || s.name.toLowerCase().includes(q) || (s.email||'').toLowerCase().includes(q)) &&
    (!cid || String(s.course_id) === cid)
  );
  renderStudentRows(filtered);
}
