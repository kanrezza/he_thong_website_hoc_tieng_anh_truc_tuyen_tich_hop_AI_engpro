// ─── COURSES (admin view all) ───────────────────────────────
let _adminCourses = [];
async function loadCourses() {
  const tbody   = document.getElementById('courses-tbody');
  tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>';
  try {
    const res  = await fetch('/api/admin/courses?limit=500', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _adminCourses = json.data.rows;
    renderCourses();
  } catch (e) { showToast('Không thể tải khóa học', 'error'); }
}

function renderCourses() {
  const tbody = document.getElementById('courses-tbody');
  const q = document.getElementById('course-search').value.trim().toLowerCase();
  const type = document.getElementById('course-type-filter').value;
  const status = document.getElementById('course-status-filter').value;
  const list = _adminCourses.filter(c =>
    (!q || c.title.toLowerCase().includes(q) || (c.teacher_name || '').toLowerCase().includes(q)) &&
    (!type || c.category_type === type) && (!status || c.status === status));
  document.getElementById('courses-count').textContent = _adminCourses.length + ' khóa học';
  document.getElementById('courses-footer-count').textContent = `Hiển thị ${list.length} / ${_adminCourses.length} khóa học`;
  if (!list.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-12 text-center text-sm text-on-surface-variant">'
      + '<span class="material-symbols-outlined text-3xl text-outline-variant block mb-2">menu_book</span>'
      + (_adminCourses.length ? 'Không có khóa học phù hợp bộ lọc.' : 'Chưa có khóa học nào.') + '</td></tr>';
    return;
  }
  tbody.innerHTML = list.map(c => {
    const students    = c.student_count   || 0;
    const completed   = c.completed_count || 0;
    const completePct = students > 0 ? Math.round(completed / students * 100) : 0;
    const expId       = `crs-exp-${c.id}`;
    const stuBtn      = students > 0
      ? `<button onclick="adminToggleExpand('${expId}','/api/admin/courses/${c.id}/students','course')"
           class="inline-flex items-center gap-1 text-secondary font-semibold hover:underline">
           ${students} học viên
           <svg id="${expId}-arrow" class="w-3 h-3 transition-transform duration-200" viewBox="0 0 12 12" fill="currentColor"><path d="M6 8L1 3h10z"/></svg>
         </button>`
      : '<span class="text-on-surface-variant">—</span>';
    return `
    <tr class="hover:bg-surface-low/50 transition-colors">
      <td class="px-5 py-3">
        <button onclick="openCourseReview(${c.id})" class="font-semibold text-on-surface text-left hover:text-secondary hover:underline">${esc(c.title)}</button>
        <p class="text-on-surface-variant">${esc(c.category_name || '—')} · ${c.lecture_count} bài giảng</p>
      </td>
      <td class="px-4 py-3 text-on-surface">${esc(c.teacher_name || '—')}</td>
      <td class="px-4 py-3">${stuBtn}</td>
      <td class="px-4 py-3">
        ${students > 0
          ? `<div class="flex items-center gap-1.5">
               <div class="w-16 bg-surface-low rounded-full h-1.5">
                 <div class="bg-secondary h-1.5 rounded-full" style="width:${completePct}%"></div>
               </div>
               <span class="text-on-surface-variant">${completePct}%</span>
             </div>`
          : '<span class="text-on-surface-variant">—</span>'}
      </td>
      <td class="px-4 py-3 text-on-surface">${Number(c.price) ? Number(c.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí'}</td>
      <td class="px-4 py-3">${courseBadge(c.status)}</td>
      <td class="px-4 py-3">
        <div class="flex flex-wrap items-center gap-3">
          <button onclick="openCourseReview(${c.id})" class="text-xs font-semibold text-secondary hover:underline">Xem</button>
          ${c.status === 'pending'
            ? `<button onclick="adminApproveCourse(${c.id})" class="text-xs font-semibold text-green-700 hover:underline">Duyệt</button>
               <button onclick="adminRejectCourse(${c.id}, this.dataset.title)" data-title="${esc(c.title)}" class="text-xs font-semibold text-on-surface-variant hover:underline">Yêu cầu sửa</button>`
            : ''}
          ${c.status === 'active' ? `<button onclick="adminLockCourse(${c.id}, true)" class="text-xs font-semibold text-on-surface-variant hover:underline">Tạm khóa</button>` : ''}
          ${c.status === 'locked' ? `<button onclick="adminLockCourse(${c.id}, false)" class="text-xs font-semibold text-green-700 hover:underline">Mở lại</button>` : ''}
          <button onclick="deleteCourse(${c.id}, this.dataset.title)" data-title="${esc(c.title)}"
            class="text-xs font-semibold text-error hover:underline">Xóa</button>
        </div>
      </td>
    </tr>
    <tr id="${expId}" class="hidden">
      <td colspan="7" class="px-5 py-3 bg-blue-50/40 border-b border-outline-variant/10">
        <div class="exp-box"><span class="text-xs text-on-surface-variant">Đang tải...</span></div>
      </td>
    </tr>`;
  }).join('');
}

async function deleteCourse(id, title) {
  document.getElementById('delete-msg').textContent = `Xóa khóa học "${title}"? Toàn bộ bài giảng, tài liệu và kết quả liên quan sẽ bị xóa. Hành động này không thể hoàn tác.`;
  const btn = document.getElementById('btn-confirm-delete');
  btn.onclick = async () => {
    closeModal('modal-delete');
    try {
      const res  = await fetch(`/api/admin/courses/${id}`, { method: 'DELETE', credentials: 'include' });
      const json = await res.json();
      if (!json.success) return showToast('Lỗi: ' + json.message, 'error');
      showToast('Đã xóa khóa học.', 'success');
      loadCourses();
      initOverview();
    } catch { showToast('Không thể kết nối server', 'error'); }
  };
  openModal('modal-delete');
}
