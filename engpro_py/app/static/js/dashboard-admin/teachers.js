// ─── TEACHERS ──────────────────────────────────────────────
async function loadTeachers() {
  try {
    const res  = await fetch('/api/admin/users?role=gv&limit=100', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const list  = json.data.rows;
    const tbody = document.getElementById('teacher-tbody');
    document.getElementById('teacher-count').textContent = list.length + ' giảng viên';
    document.getElementById('teachers-footer-count').textContent = `Hiển thị ${list.length} / ${list.length} giảng viên`;
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-12 text-center text-sm text-on-surface-variant">'
        + '<span class="material-symbols-outlined text-3xl text-outline-variant block mb-2">group</span>Chưa có giảng viên nào.</td></tr>';
      return;
    }
    const statusBadge = s => s === 'active'
      ? '<span class="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-semibold">Hoạt động</span>'
      : '<span class="px-2 py-0.5 bg-red-100 text-error rounded-full text-xs font-semibold">Chờ duyệt</span>';
    tbody.innerHTML = list.map(t => `
      <tr class="hover:bg-surface-low/50 transition-colors data-row" data-name="${esc(t.name.toLowerCase() + ' ' + t.email.toLowerCase())}" data-specialty="${esc(t.specialty || '')}">
        <td class="px-5 py-3">
          <div class="flex items-center gap-3">
            <div class="w-8 h-8 rounded-full bg-secondary/15 flex items-center justify-center text-secondary font-bold text-sm shrink-0">
              ${esc(t.name.charAt(0).toUpperCase())}
            </div>
            <div>
              <p class="font-semibold text-on-surface">${esc(t.name)}</p>
              <p class="text-on-surface-variant">${esc(t.email)}</p>
            </div>
          </div>
        </td>
        <td class="px-4 py-3">${t.specialty ? esc(t.specialty) : '<span class="text-outline">—</span>'}</td>
        <td class="px-4 py-3">${statusBadge(t.status)}</td>
        <td class="px-4 py-3">
          ${t.cv_url
            ? `<button onclick="viewCV(this.dataset.cv, this.dataset.name, ${t.id})" data-cv="${esc(t.cv_url)}" data-name="${esc(t.name)}"
                 class="flex items-center gap-1 text-xs font-semibold text-secondary hover:underline">
                 <span class="material-symbols-outlined text-sm">description</span>Xem CV
               </button>`
            : '<span class="text-outline text-xs">Chưa có</span>'}
        </td>
        <td class="px-4 py-3 text-on-surface-variant">${new Date(t.created_at).toLocaleDateString('vi-VN')}</td>
        <td class="px-4 py-3">
          <div class="flex items-center gap-2">
            ${t.status === 'locked'
              ? `<button onclick="approveTeacher(${t.id})" class="text-xs font-semibold text-green-700 hover:underline flex items-center gap-0.5">
                   <span class="material-symbols-outlined text-sm">check_circle</span>Duyệt
                 </button>`
              : ''}
            <button onclick="deleteTeacher(${t.id}, this.dataset.name)" data-name="${esc(t.name)}"
              class="text-xs font-semibold text-error hover:underline">Xóa</button>
          </div>
        </td>
      </tr>`).join('');
  } catch (e) { showToast('Không thể tải danh sách giảng viên', 'error'); }
}

function viewCV(cvUrl, name, userId) {
  document.getElementById('cv-modal-name').textContent = name;
  const fullUrl = '/' + cvUrl;
  document.getElementById('cv-iframe').src       = fullUrl;
  document.getElementById('cv-download-link').href = fullUrl;
  openModal('modal-view-cv');
}

async function approveTeacher(id) {
  try {
    const res  = await fetch(`/api/admin/users/${id}/toggle`, { method: 'POST', credentials: 'include' });
    const json = await res.json();
    if (!json.success) return showToast('Lỗi: ' + json.message, 'error');
    showToast('Đã kích hoạt tài khoản giảng viên!', 'success');
    loadTeachers();
  } catch { showToast('Không thể kết nối server', 'error'); }
}

function filterTeachers() {
  const q = document.getElementById('teacher-search').value.toLowerCase().trim();
  const specialty = document.getElementById('teacher-specialty-filter').value;
  let shown = 0;
  const rows = document.querySelectorAll('#teacher-tbody .data-row');
  rows.forEach(row => {
    const visible = (!q || row.dataset.name.includes(q)) && (!specialty || row.dataset.specialty === specialty);
    row.style.display = visible ? '' : 'none';
    if (visible) shown++;
  });
  document.getElementById('teachers-footer-count').textContent = `Hiển thị ${shown} / ${rows.length} giảng viên`;
}

function openAddTeacher() {
  ['nt-name', 'nt-email', 'nt-phone'].forEach(id => { document.getElementById(id).value = ''; });
  // Mật khẩu tạm ngẫu nhiên 10 ký tự, admin có thể sửa trước khi lưu
  const chars = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  document.getElementById('nt-password').value = Array.from(crypto.getRandomValues(new Uint32Array(10)), n => chars[n % chars.length]).join('');
  document.getElementById('nt-error').classList.add('hidden');
  openModal('modal-add-teacher');
}

async function submitAddTeacher() {
  const val = id => document.getElementById(id).value.trim();
  const errorEl = document.getElementById('nt-error');
  const btn = document.getElementById('btn-add-teacher');
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/admin/users', {
      method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: val('nt-name'), email: val('nt-email'), password: document.getElementById('nt-password').value, phone: val('nt-phone'), specialty: val('nt-specialty'), role: 'gv' }),
    })).json();
    if (!json.success) { errorEl.textContent = json.message || 'Không thêm được giảng viên'; errorEl.classList.remove('hidden'); return; }
    closeModal('modal-add-teacher');
    showToast('Đã thêm giảng viên. Hãy gửi email và mật khẩu tạm cho giảng viên.', 'success');
    loadTeachers();
  } catch { errorEl.textContent = 'Không thể kết nối server'; errorEl.classList.remove('hidden'); }
  finally { btn.disabled = false; }
}

async function deleteTeacher(id, name) {
  document.getElementById('delete-msg').textContent = `Xóa tài khoản giảng viên "${name}"? Hành động này không thể hoàn tác.`;
  const btn = document.getElementById('btn-confirm-delete');
  btn.onclick = async () => {
    closeModal('modal-delete');
    try {
      const res  = await fetch(`/api/admin/users/${id}`, { method: 'DELETE', credentials: 'include' });
      const json = await res.json();
      if (!json.success) return showToast('Lỗi: ' + json.message, 'error');
      showToast('Đã xóa tài khoản giảng viên.', 'success');
      loadTeachers();
      initOverview();
    } catch { showToast('Không thể kết nối server', 'error'); }
  };
  openModal('modal-delete');
}
