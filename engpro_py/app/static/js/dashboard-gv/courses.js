// ── GV Courses ────────────────────────────────────────────
const COURSE_STATUS = {
  draft:    { label: 'Bản nháp',        cls: 'bg-gray-100 text-gray-700' },
  pending:  { label: 'Chờ duyệt',       cls: 'bg-amber-100 text-amber-700' },
  active:   { label: 'Đang hoạt động',  cls: 'bg-green-100 text-green-700' },
  rejected: { label: 'Cần chỉnh sửa',   cls: 'bg-red-100 text-error' },
  locked:   { label: 'Admin tạm khóa',  cls: 'bg-gray-200 text-gray-700' },
};
function courseStatusBadge(status) {
  const x = COURSE_STATUS[status] || { label: status, cls: 'bg-gray-100 text-gray-600' };
  return `<span class="px-2 py-0.5 ${x.cls} rounded-full text-xs font-semibold whitespace-nowrap">${esc(x.label)}</span>`;
}
const fmtDateVN = d => (d ? new Date(d).toLocaleDateString('vi-VN') : '');

async function loadGVCourses() {
  try {
    const res  = await fetch('/api/gv/courses', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const list = json.data;
    _gvCourses = list;
    renderCourseStatusSummary(list);
    const container = document.getElementById('gv-courses-list');
    document.getElementById('gv-courses-count').textContent = list.length + ' khóa học';
    if (!list.length) {
      container.innerHTML = `
        <div class="bg-white rounded-2xl border border-outline-variant/40 p-12 flex flex-col items-center justify-center text-center">
          <span class="material-symbols-outlined text-5xl text-outline-variant mb-4">menu_book</span>
          <h3 class="font-bold text-primary text-base mb-1">Chưa có khóa học nào</h3>
          <p class="text-sm text-on-surface-variant mb-5 max-w-sm">Tạo bản nháp, soạn bài giảng rồi gửi admin duyệt. Sau khi được duyệt, học viên có thể đăng ký.</p>
          <button onclick="openModal('modal-course')" class="flex items-center gap-2 px-5 py-2.5 bg-secondary text-white rounded-xl text-sm font-semibold hover:opacity-90">
            <span class="material-symbols-outlined text-base">add</span> Tạo khóa học mới
          </button>
        </div>`;
      return;
    }
    container.innerHTML = `<div class="grid gap-4 md:grid-cols-2">` + list.map(c => {
      const counts = [`${c.lecture_count} bài giảng`, `${c.material_count} tài liệu`, `${c.test_count} bài kiểm tra`, `${c.student_count} học viên`];
      const note = c.status === 'rejected' && c.reject_reason
        ? `<p class="text-xs text-error bg-red-50 rounded-lg px-2.5 py-1.5 mt-3 line-clamp-2"><strong>Admin góp ý:</strong> ${esc(c.reject_reason)}</p>`
        : c.status === 'pending' ? `<p class="text-xs text-amber-800 bg-amber-50 rounded-lg px-2.5 py-1.5 mt-3">Đã gửi duyệt ${fmtDateVN(c.submitted_at)}, đang chờ admin xem nội dung.</p>`
        : c.status === 'draft' ? '<p class="text-xs text-on-surface-variant bg-surface-low rounded-lg px-2.5 py-1.5 mt-3">Học viên chưa thấy khóa học. Soạn đủ nội dung rồi gửi duyệt.</p>'
        : '';
      return `
      <div class="bg-white rounded-2xl border border-outline-variant/40 p-5 hover:shadow-md transition-shadow flex flex-col">
        <div class="flex items-start justify-between gap-3">
          <div class="flex-grow min-w-0">
            <button onclick="openCourseEditor(${c.id})" class="font-bold text-primary text-sm text-left hover:underline line-clamp-2">${esc(c.title)}</button>
            <p class="text-xs text-on-surface-variant mt-0.5">${esc(c.category_name || 'Chưa chọn danh mục')} · ${esc(c.level || 'Cơ bản')}</p>
          </div>
          ${courseStatusBadge(c.status)}
        </div>
        ${note}
        <p class="flex flex-wrap gap-x-3 gap-y-1 text-xs text-on-surface-variant mt-3">${counts.map(t => `<span>${t}</span>`).join('')}
          ${c.rating_count ? `<span class="text-amber-600 font-semibold">★ ${Number(c.avg_rating).toFixed(1)} (${c.rating_count})</span>` : ''}</p>
        <p class="flex items-center gap-1.5 text-xs mt-2 ${c.due_weekday ? 'text-on-surface' : 'text-on-surface-variant'}">
          <span class="material-symbols-outlined text-base ${c.due_weekday ? 'text-secondary' : 'text-outline'}">event</span>
          ${c.due_weekday ? `Hạn nộp ${EngProDeadline.WEEKDAYS[c.due_weekday]} lúc ${String(c.due_time).slice(0, 5)} hằng tuần` : 'Chưa đặt hạn nộp bài'}
        </p>
        <div class="flex flex-wrap items-center gap-2 border-t border-outline-variant/20 pt-3 mt-auto">
          <span class="text-sm font-semibold text-primary mr-auto">${Number(c.price) ? Number(c.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí'}</span>
          <a href="course-detail.html?id=${c.id}" target="_blank" rel="noopener" class="px-3 py-1.5 text-xs font-semibold text-on-surface-variant border border-outline-variant rounded-lg hover:bg-surface-low">Xem trang</a>
          <button onclick="openCourseEditor(${c.id})" class="px-3 py-1.5 text-xs font-semibold text-white bg-secondary rounded-lg hover:opacity-90">
            ${['draft', 'rejected'].includes(c.status) ? 'Soạn nội dung' : 'Quản lý nội dung'}
          </button>
          ${!c.student_count && c.status !== 'active' ? `<button onclick="deleteGVCourse(${c.id}, this.dataset.title)" data-title="${esc(c.title)}" class="px-2 py-1.5 text-xs font-semibold text-error hover:underline">Xóa</button>` : ''}
        </div>
      </div>`;
    }).join('') + `</div>`;
  } catch (e) { showToast('Không thể tải khóa học', 'error'); }
}

// Ô "Trạng thái khóa học" ở trang Tổng quan
function renderCourseStatusSummary(list) {
  const box = document.getElementById('ov-course-status');
  if (!box) return;
  const count = st => list.filter(c => c.status === st).length;
  const rows = [
    ['draft', 'Bản nháp', 'edit_note', 'text-gray-600'],
    ['rejected', 'Cần chỉnh sửa', 'error', 'text-error'],
    ['pending', 'Chờ admin duyệt', 'hourglass_top', 'text-amber-600'],
    ['active', 'Đang hoạt động', 'check_circle', 'text-green-600'],
  ].filter(([st]) => count(st));
  box.innerHTML = rows.length
    ? rows.map(([st, label, iconName, cls]) => `
        <button onclick="showSection('courses')" class="w-full flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-surface-low">
          <span class="material-symbols-outlined text-lg ${cls}">${iconName}</span>
          <span class="flex-1 text-left text-on-surface">${label}</span>
          <span class="font-bold text-primary">${count(st)}</span>
        </button>`).join('')
    : '<p class="text-xs">Chưa có khóa học nào.</p>';
}

async function deleteGVCourse(id, title) {
  if (!confirm(`Xóa khóa học "${title}"? Toàn bộ bài giảng, video, tài liệu và bài kiểm tra của khóa sẽ bị xóa.`)) return;
  try {
    const json = await (await fetch('/api/gv/courses/' + id, { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không xóa được khóa học', 'error'); return; }
    showToast('Đã xóa khóa học', 'success');
    if (_ceCourseId === id) showSection('courses'); else loadGVCourses();
  } catch { showToast('Không thể kết nối server.', 'error'); }
}

async function loadCategoryOptions() {
  try {
    const res  = await fetch('/api/admin/categories', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const sel = document.getElementById('course-category');
    sel.innerHTML = '<option value="">-- Chọn danh mục --</option>'
      + json.data.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join('');
  } catch {}
}

async function submitGVCourse() {
  const title    = document.getElementById('course-title').value.trim();
  const catId    = document.getElementById('course-category').value;
  const desc     = document.getElementById('course-desc').value.trim();
  const price    = document.getElementById('course-price').value || 0;
  const errBox   = document.getElementById('course-form-error');
  const errMsg   = document.getElementById('course-form-error-msg');

  if (!title) { errMsg.textContent = 'Vui lòng nhập tên khóa học.'; errBox.classList.remove('hidden'); return; }
  if (!catId) { errMsg.textContent = 'Vui lòng chọn danh mục.';     errBox.classList.remove('hidden'); return; }
  errBox.classList.add('hidden');

  const btn = document.getElementById('btn-submit-course');
  btn.disabled = true; btn.innerHTML = '<span class="material-symbols-outlined text-base animate-spin">sync</span> Đang tạo...';

  try {
    const res  = await fetch('/api/gv/courses', {
      method:  'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title, category_id: catId, description: desc, price,
        level: document.getElementById('course-level').value,
        band_from: document.getElementById('course-band-from').value.trim(),
        band_to: document.getElementById('course-band-to').value.trim(),
      }),
    });
    const json = await res.json();
    if (!json.success) {
      errMsg.textContent = json.message || 'Gửi thất bại.';
      errBox.classList.remove('hidden');
      return;
    }
    closeModal('modal-course');
    // Reset form
    document.getElementById('course-title').value = '';
    document.getElementById('course-category').value = '';
    document.getElementById('course-desc').value = '';
    document.getElementById('course-price').value = '';
    document.getElementById('course-level').value = 'Cơ bản';
    document.getElementById('course-band-from').value = '';
    document.getElementById('course-band-to').value = '';
    showToast('Đã tạo bản nháp. Thêm bài giảng rồi gửi duyệt khi đã đủ nội dung.', 'success');
    openCourseEditor(json.data.id);
  } catch {
    errMsg.textContent = 'Không thể kết nối server.';
    errBox.classList.remove('hidden');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<span class="material-symbols-outlined text-base">edit_note</span>Tạo bản nháp';
  }
}
