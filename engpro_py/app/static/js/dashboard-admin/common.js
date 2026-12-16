function openModal(id) { document.getElementById(id).classList.remove('hidden'); }

function confirmDelete(name) {
  document.getElementById('delete-msg').textContent = `Bạn có chắc muốn xóa "${name}"? Hành động này không thể hoàn tác.`;
  openModal('modal-delete');
}

function showToast(msg, type = 'success') {
  const t = document.createElement('div');
  t.className = `fixed bottom-6 right-6 z-[100] px-5 py-3 rounded-2xl shadow-xl text-sm font-semibold text-white flex items-center gap-2 transition-all ${type === 'success' ? 'bg-green-600' : 'bg-error'}`;
  t.innerHTML = `<span class="material-symbols-outlined text-base">${type === 'success' ? 'check_circle' : 'cancel'}</span>${esc(msg)}`;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3000);
}

// Đóng modal khi click backdrop
document.querySelectorAll('[id^="modal-"]').forEach(modal => {
  modal.addEventListener('click', e => {
    if (e.target !== modal) return;
    if (modal.id === 'modal-admin-questions') closeAdminQModal();
    else modal.classList.add('hidden');
  });
});

// ─── STUDENTS ──────────────────────────────────────────────
// ── Expand toggle dùng chung cho Courses & Students ───────────
async function adminToggleExpand(rowId, apiUrl, type) {
  const row     = document.getElementById(rowId);
  const arrowEl = document.getElementById(rowId + '-arrow');
  const isOpen  = !row.classList.contains('hidden');
  row.classList.toggle('hidden', isOpen);
  if (arrowEl) arrowEl.style.transform = isOpen ? '' : 'rotate(180deg)';
  if (!isOpen && !row.dataset.loaded) {
    row.dataset.loaded = '1';
    const box = row.querySelector('.exp-box');
    try {
      const res  = await fetch(apiUrl, { credentials: 'include' });
      const json = await res.json();
      box.innerHTML = json.success
        ? adminRenderExpand(json.data, type)
        : '<p class="text-xs text-error">Lỗi tải dữ liệu</p>';
    } catch { box.innerHTML = '<p class="text-xs text-error">Không thể kết nối server</p>'; }
  }
}

const _enrollStatusLabel = {
  active:    '<span class="px-1.5 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-semibold">Đang học</span>',
  completed: '<span class="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs font-semibold">Hoàn thành</span>',
  pending:   '<span class="px-1.5 py-0.5 bg-amber-100 text-amber-700 rounded-full text-xs font-semibold">Chờ duyệt</span>',
  rejected:  '<span class="px-1.5 py-0.5 bg-red-100 text-error rounded-full text-xs font-semibold">Từ chối</span>',
};

function adminRenderExpand(data, type) {
  if (!data.length)
    return '<p class="text-xs text-on-surface-variant italic py-1">Không có dữ liệu.</p>';

  if (type === 'course') {
    // Danh sách học sinh đăng ký khóa này
    return `<div class="flex flex-wrap gap-2">
      ${data.map(u => {
        const pct = u.progress_percent || 0;
        const barW = Math.min(pct, 100);
        return `
        <div class="flex items-center gap-2.5 px-3 py-2 bg-white rounded-xl border border-outline-variant/30 text-xs min-w-[200px]">
          <div class="w-7 h-7 rounded-full bg-accent/15 flex items-center justify-center text-accent font-bold shrink-0">
            ${esc(u.name.charAt(0).toUpperCase())}
          </div>
          <div class="flex-grow min-w-0">
            <p class="font-semibold text-on-surface truncate">${esc(u.name)}</p>
            <p class="text-on-surface-variant truncate">${esc(u.email)}</p>
          </div>
          <div class="shrink-0 text-right">
            ${_enrollStatusLabel[u.status] || u.status}
            <div class="flex items-center gap-1 mt-1">
              <div class="w-12 bg-surface-low rounded-full h-1">
                <div class="bg-secondary h-1 rounded-full" style="width:${barW}%"></div>
              </div>
              <span class="text-secondary font-semibold">${pct}%</span>
            </div>
          </div>
        </div>`;
      }).join('')}
    </div>`;
  }

  if (type === 'student') {
    // Danh sách khóa học học viên đã đăng ký
    return `<div class="flex flex-wrap gap-2">
      ${data.map(c => {
        const pct  = c.progress_percent || 0;
        const barW = Math.min(pct, 100);
        return `
        <div class="flex items-center gap-2.5 px-3 py-2 bg-white rounded-xl border border-outline-variant/30 text-xs min-w-[220px]">
          <div class="flex-grow min-w-0">
            <p class="font-semibold text-on-surface truncate">${esc(c.title)}</p>
            <p class="text-on-surface-variant">${esc(c.category_name || '—')}</p>
          </div>
          <div class="shrink-0 text-right">
            ${_enrollStatusLabel[c.status] || c.status}
            <div class="flex items-center gap-1 mt-1">
              <div class="w-12 bg-surface-low rounded-full h-1">
                <div class="bg-secondary h-1 rounded-full" style="width:${barW}%"></div>
              </div>
              <span class="text-secondary font-semibold">${pct}%</span>
            </div>
          </div>
        </div>`;
      }).join('')}
    </div>`;
  }
  return '';
}
