async function loadStudents() {
  const tbody   = document.getElementById('student-tbody');
  const countEl = document.getElementById('student-count');
  tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-10 text-center text-sm text-on-surface-variant">Đang tải...</td></tr>';
  try {
    const res  = await fetch('/api/admin/students-progress', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const list = json.data;
    countEl.textContent = list.length + ' học viên';
    const footer = document.getElementById('students-footer-count');
    if (footer) footer.textContent = `Hiển thị ${list.length} / ${list.length} học viên`;
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="px-5 py-12 text-center text-sm text-on-surface-variant">'
        + '<span class="material-symbols-outlined text-3xl text-outline-variant block mb-2">people</span>Chưa có học viên nào.</td></tr>';
      return;
    }
    tbody.innerHTML = list.map(u => {
      const enrolled = u.courses_enrolled || 0;
      return `
      <tr class="hover:bg-surface-low/50 transition-colors data-row" data-name="${esc(u.name.toLowerCase() + ' ' + u.email.toLowerCase())}" data-status="${esc(u.status)}">
        <td class="px-5 py-3.5">
          <div class="flex items-center gap-3">
            <div class="w-8 h-8 rounded-full bg-accent/15 flex items-center justify-center text-accent font-bold text-sm shrink-0">
              ${esc(u.name.charAt(0).toUpperCase())}
            </div>
            <div>
              <p class="font-semibold text-on-surface">${esc(u.name)}</p>
              <p class="text-on-surface-variant">${esc(u.email)}</p>
            </div>
          </div>
        </td>
        <td class="px-4 py-3.5 font-semibold text-on-surface">${enrolled} khóa</td>
        <td class="px-4 py-3.5 text-on-surface-variant">${new Date(u.created_at).toLocaleDateString('vi-VN')}</td>
        <td class="px-4 py-3.5">
          ${u.status === 'active'
            ? '<span class="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-semibold">Hoạt động</span>'
            : '<span class="px-2 py-0.5 bg-red-100 text-error rounded-full text-xs font-semibold">Đã khóa</span>'}
        </td>
        <td class="px-4 py-3.5">
          <div class="flex items-center gap-3">
            <button onclick="openStudentDrawer(${u.id})"
              class="text-xs font-semibold text-secondary hover:underline">Xem thêm</button>
            <button onclick="deleteUser(${u.id}, this.dataset.name)" data-name="${esc(u.name)}"
              class="text-xs font-semibold text-error hover:underline">Xóa</button>
          </div>
        </td>
      </tr>`;
    }).join('');
  } catch (e) { showToast('Không thể tải danh sách học viên', 'error'); }
}

async function deleteUser(id, name) {
  document.getElementById('delete-msg').textContent = `Xóa tài khoản học viên "${name}"? Hành động này không thể hoàn tác.`;
  const btn = document.getElementById('btn-confirm-delete');
  btn.onclick = async () => {
    closeModal('modal-delete');
    try {
      const res  = await fetch(`/api/admin/users/${id}`, { method: 'DELETE', credentials: 'include' });
      const json = await res.json();
      if (!json.success) return showToast('Lỗi: ' + json.message, 'error');
      showToast('Đã xóa tài khoản học viên.', 'success');
      loadStudents();
      // Cập nhật lại stat cards
      initOverview();
    } catch { showToast('Không thể kết nối server', 'error'); }
  };
  openModal('modal-delete');
}

function filterStudents() {
  const q = document.getElementById('student-search').value.toLowerCase().trim();
  const status = document.getElementById('student-status-filter').value;
  let shown = 0;
  const rows = document.querySelectorAll('#student-tbody .data-row');
  rows.forEach(row => {
    const visible = (!q || row.dataset.name.includes(q)) && (!status || row.dataset.status === status);
    row.style.display = visible ? '' : 'none';
    if (visible) shown++;
  });
  document.getElementById('students-footer-count').textContent = `Hiển thị ${shown} / ${rows.length} học viên`;
}

// ── Student detail drawer ──────────────────────────────────
async function openStudentDrawer(userId) {
  const drawer  = document.getElementById('student-drawer');
  const overlay = document.getElementById('drawer-overlay');
  const content = document.getElementById('drawer-content');
  const header  = document.getElementById('drawer-header');

  // Mở drawer trước, rồi fetch
  overlay.classList.remove('hidden');
  drawer.classList.remove('translate-x-full');
  content.innerHTML = `
    <div class="flex flex-col items-center justify-center py-16 text-on-surface-variant">
      <span class="material-symbols-outlined text-4xl animate-spin mb-2">sync</span>
      <p class="text-sm">Đang tải...</p>
    </div>`;
  header.innerHTML = '';

  try {
    const res  = await fetch(`/api/admin/users/${userId}/progress`, { credentials: 'include' });
    const json = await res.json();
    if (!json.success) throw new Error(json.message);
    const { user, courses } = json.data;

    header.innerHTML = `
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-full bg-accent/15 flex items-center justify-center text-accent font-bold text-base shrink-0">
          ${esc(user.name.charAt(0).toUpperCase())}
        </div>
        <div>
          <p class="font-bold text-primary text-sm">${esc(user.name)}</p>
          <p class="text-xs text-on-surface-variant">${esc(user.email)}</p>
        </div>
      </div>`;

    if (!courses.length) {
      content.innerHTML = `
        <div class="flex flex-col items-center justify-center py-16 text-center">
          <span class="material-symbols-outlined text-4xl text-outline-variant mb-3">menu_book</span>
          <p class="text-sm text-on-surface-variant">Học viên chưa đăng ký khóa học nào.</p>
        </div>`;
      return;
    }

    const CAT = { IELTS:'bg-blue-100 text-blue-700', TOEFL:'bg-purple-100 text-purple-700', TOEIC:'bg-green-100 text-green-700' };
    const ENROLL_BADGE = {
      active:    '<span class="px-1.5 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-semibold">Đang học</span>',
      completed: '<span class="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs font-semibold">Hoàn thành</span>',
      pending:   '<span class="px-1.5 py-0.5 bg-amber-100 text-amber-700 rounded-full text-xs font-semibold">Chờ duyệt</span>',
      rejected:  '<span class="px-1.5 py-0.5 bg-red-100 text-error rounded-full text-xs font-semibold">Từ chối</span>',
    };

    // Tổng tiền các khóa đã đăng ký (không tính rejected)
    const paidCourses = courses.filter(c => c.enroll_status !== 'rejected');
    const totalPaid   = paidCourses.reduce((s, c) => s + (Number(c.price) || 0), 0);
    const fmtVND = n => n > 0 ? Number(n).toLocaleString('vi-VN') + ' ₫' : 'Miễn phí';

    // Inject tổng tiền vào sub-header
    const subHeader = document.getElementById('drawer-sub-header');
    if (subHeader) {
      subHeader.innerHTML = `
        <div class="flex items-center justify-between">
          <p class="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Khóa học &amp; Điểm kiểm tra</p>
          <div class="text-right">
            <p class="text-xs text-on-surface-variant">Tổng đã thanh toán</p>
            <p class="text-sm font-bold text-accent">${fmtVND(totalPaid)}</p>
          </div>
        </div>`;
    }

    content.innerHTML = courses.map(c => {
      const pct      = c.progress_percent || 0;
      const typeKey  = (c.category_type || '').toUpperCase();
      const catCls   = CAT[typeKey] || 'bg-gray-100 text-gray-600';
      const done     = c.tests.filter(t => t.score !== null).length;
      const passed   = c.tests.filter(t => t.passed).length;
      const priceStr = c.price > 0 ? Number(c.price).toLocaleString('vi-VN') + ' ₫' : 'Miễn phí';

      const chips = c.tests.length === 0
        ? '<p class="text-xs text-on-surface-variant italic">Khóa chưa có bài kiểm tra.</p>'
        : c.tests.map(t => {
            if (t.score === null)
              return `<span class="px-2 py-1 rounded-lg text-xs font-medium bg-surface-low text-on-surface-variant border border-outline-variant/30" title="${esc(t.test_title)}">${esc(t.test_title)}: —</span>`;
            return t.passed
              ? `<span class="px-2 py-1 rounded-lg text-xs font-semibold bg-green-100 text-green-700 border border-green-200" title="${esc(t.test_title)}">${esc(t.test_title)}: ${t.score}% ✓</span>`
              : `<span class="px-2 py-1 rounded-lg text-xs font-semibold bg-red-100 text-error border border-red-200" title="${esc(t.test_title)}">${esc(t.test_title)}: ${t.score}% ✗</span>`;
          }).join('');

      return `
        <div class="bg-white rounded-2xl border border-outline-variant/30 overflow-hidden">
          <!-- Course header -->
          <div class="px-4 py-3 flex items-start gap-3 border-b border-outline-variant/10">
            <div class="flex-grow min-w-0">
              <div class="flex items-center gap-1.5 mb-1 flex-wrap">
                <span class="text-xs font-semibold ${catCls} px-2 py-0.5 rounded-full">${esc(c.category_name || typeKey)}</span>
                ${ENROLL_BADGE[c.enroll_status] || ''}
              </div>
              <p class="text-sm font-bold text-primary leading-snug">${esc(c.course_title)}</p>
            </div>
            <div class="text-right shrink-0">
              <p class="text-xs font-bold ${c.price > 0 ? 'text-accent' : 'text-green-600'}">${priceStr}</p>
              <p class="text-xs text-secondary font-semibold mt-0.5">${pct}% hoàn thành</p>
            </div>
          </div>
          <!-- Progress bar -->
          <div class="px-4 py-2 bg-surface-low/50">
            <div class="h-1.5 bg-outline-variant/20 rounded-full overflow-hidden">
              <div class="h-full bg-secondary rounded-full" style="width:${pct}%"></div>
            </div>
          </div>
          <!-- Test chips -->
          <div class="px-4 py-3">
            <div class="flex flex-wrap gap-1.5">${chips}</div>
            ${c.tests.length ? `<p class="text-xs text-on-surface-variant mt-2">${done}/${c.tests.length} đã làm · <span class="text-green-600 font-semibold">${passed} đạt</span></p>` : ''}
          </div>
        </div>`;
    }).join('');

  } catch (e) {
    content.innerHTML = `<p class="text-sm text-error text-center py-8">Lỗi: ${esc(e.message || 'Không thể tải dữ liệu')}</p>`;
  }
}

function closeStudentDrawer() {
  document.getElementById('student-drawer').classList.add('translate-x-full');
  document.getElementById('drawer-overlay').classList.add('hidden');
}
