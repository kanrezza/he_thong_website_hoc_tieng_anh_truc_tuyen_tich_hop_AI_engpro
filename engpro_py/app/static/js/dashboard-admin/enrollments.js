// ── Duyệt đăng ký học ─────────────────────────────────────
async function loadEnrollments() {
  const list = document.getElementById('enrollments-list');
  const count = document.getElementById('enrollments-count');
  try {
    const res  = await fetch('/api/admin/enrollments?status=pending', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    const rows = json.data;
    count.textContent = rows.length + ' yêu cầu chờ duyệt';
    setNavBadge('enrollments-badge', rows.length);
    if (!rows.length) {
      list.innerHTML = `
        <div class="bg-white rounded-2xl border border-outline-variant/40 p-12 flex flex-col items-center justify-center text-center">
          <span class="material-symbols-outlined text-5xl text-outline-variant mb-4">how_to_reg</span>
          <h3 class="font-bold text-primary text-base mb-1">Không có yêu cầu chờ duyệt</h3>
          <p class="text-sm text-on-surface-variant">Khi học viên đăng ký khóa học, yêu cầu sẽ xuất hiện tại đây.</p>
        </div>`;
      return;
    }
    list.innerHTML = rows.map(r => `
      <div class="bg-white rounded-2xl border border-outline-variant/40 p-5 flex items-center justify-between gap-4">
        <div class="flex items-center gap-4 min-w-0">
          <div class="w-10 h-10 rounded-full bg-secondary/15 flex items-center justify-center text-secondary font-bold text-base shrink-0">
            ${esc(r.user_name.charAt(0).toUpperCase())}
          </div>
          <div class="min-w-0">
            <p class="font-semibold text-on-surface truncate">${esc(r.user_name)}</p>
            <p class="text-xs text-on-surface-variant">${esc(r.user_email)}</p>
          </div>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <span class="px-2.5 py-1 bg-blue-50 text-secondary rounded-lg text-xs font-semibold">${esc(r.category_name || '')}</span>
        </div>
        <div class="flex-grow min-w-0 px-2">
          <p class="text-sm font-semibold text-primary truncate">${esc(r.course_title)}</p>
          <p class="text-xs text-on-surface-variant">${new Date(r.enrolled_at).toLocaleDateString('vi-VN')}
            ${r.vnpay_status ? ` · <span class="font-semibold ${r.vnpay_status === 'failed' ? 'text-error' : 'text-amber-700'}">${r.vnpay_status === 'failed' ? 'Thanh toán VNPay thất bại' : 'Đang thanh toán qua VNPay'}</span>` : (Number(r.price) > 0 ? ' · Chuyển khoản, cần đối soát' : ' · Miễn phí')}</p>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <button onclick="approveEnrollment(${r.id})"
            class="flex items-center gap-1 px-3 py-2 bg-green-600 text-white text-xs font-semibold rounded-xl hover:opacity-90 transition-opacity">
            <span class="material-symbols-outlined text-sm">check_circle</span>Duyệt
          </button>
          <button onclick="rejectEnrollment(${r.id})"
            class="flex items-center gap-1 px-3 py-2 border border-error text-error text-xs font-semibold rounded-xl hover:bg-red-50 transition-colors">
            <span class="material-symbols-outlined text-sm">cancel</span>Từ chối
          </button>
        </div>
      </div>`).join('');
  } catch (e) { showToast('Không thể tải danh sách đăng ký', 'error'); }
}

async function approveEnrollment(id) {
  try {
    const res  = await fetch(`/api/admin/enrollments/${id}`, {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'approve' }),
    });
    const json = await res.json();
    if (json.success) { showToast('Đã duyệt đăng ký thành công!', 'success'); loadEnrollments(); }
    else showToast('Lỗi: ' + json.message, 'error');
  } catch { showToast('Lỗi kết nối', 'error'); }
}

async function rejectEnrollment(id) {
  if (!confirm('Bạn có chắc muốn từ chối đăng ký này?')) return;
  try {
    const res  = await fetch(`/api/admin/enrollments/${id}`, {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'reject' }),
    });
    const json = await res.json();
    if (json.success) { showToast('Đã từ chối đăng ký', 'info'); loadEnrollments(); }
    else showToast('Lỗi: ' + json.message, 'error');
  } catch { showToast('Lỗi kết nối', 'error'); }
}
