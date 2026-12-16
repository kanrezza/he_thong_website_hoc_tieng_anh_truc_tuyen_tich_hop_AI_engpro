// ─── CATEGORIES ────────────────────────────────────────────
async function loadCategories() {
  try {
    const res  = await fetch('/api/admin/categories', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) { showToast('Lỗi tải danh mục: ' + json.message, 'error'); return; }
    const cats  = json.data;
    const tbody = document.getElementById('cat-tbody');
    document.getElementById('cat-count').textContent = cats.length + ' danh mục';
    if (!cats.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-12 text-center text-sm text-on-surface-variant">'
        + '<span class="material-symbols-outlined text-3xl text-outline-variant block mb-2">category</span>'
        + 'Chưa có danh mục nào. Nhấn <strong>+ Thêm môn</strong> để bắt đầu.</td></tr>';
      return;
    }
    const typeColor = { IELTS: 'bg-blue-100 text-blue-700', TOEFL: 'bg-purple-100 text-purple-700', TOEIC: 'bg-green-100 text-green-700' };
    tbody.innerHTML = cats.map((c, i) => `
      <tr class="hover:bg-surface-low/50 transition-colors">
        <td class="px-5 py-3 text-on-surface-variant font-medium">${i + 1}</td>
        <td class="px-4 py-3 font-semibold text-on-surface">${esc(c.name)}</td>
        <td class="px-4 py-3"><span class="px-2 py-0.5 rounded-full text-xs font-semibold ${typeColor[c.type] || 'bg-gray-100 text-gray-700'}">${c.type}</span></td>
        <td class="px-4 py-3">${c.course_count}</td>
        <td class="px-4 py-3">${c.student_count}</td>
        <td class="px-4 py-3">
          <button onclick="deleteCategory(${c.id}, this.dataset.name)" data-name="${esc(c.name)}"
            class="text-error hover:underline text-xs font-medium flex items-center gap-0.5">
            <span class="material-symbols-outlined text-sm">delete</span>Xóa
          </button>
        </td>
      </tr>`).join('');
  } catch (e) {
    showToast('Không thể kết nối server', 'error');
  }
}

async function submitAddCat() {
  const name = document.getElementById('cat-name').value.trim();
  const type = document.getElementById('cat-type').value;
  const desc = document.getElementById('cat-desc').value.trim();
  if (!name) { document.getElementById('cat-name').focus(); showToast('Vui lòng nhập tên môn', 'error'); return; }
  const btn = document.querySelector('#modal-add-cat button:last-child');
  btn.disabled = true; btn.textContent = 'Đang lưu...';
  try {
    const res  = await fetch('/api/admin/categories', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ name, type, description: desc }),
    });
    const json = await res.json();
    if (!json.success) { showToast('Lỗi: ' + json.message, 'error'); return; }
    closeModal('modal-add-cat');
    document.getElementById('cat-name').value = '';
    document.getElementById('cat-desc').value = '';
    showToast('Đã thêm danh mục thành công!', 'success');
    loadCategories();
  } catch (e) {
    showToast('Không thể kết nối server', 'error');
  } finally {
    btn.disabled = false; btn.textContent = 'Thêm danh mục';
  }
}

function deleteCategory(id, name) {
  document.getElementById('delete-msg').textContent = `Bạn có chắc muốn xóa danh mục "${name}"? Hành động này không thể hoàn tác.`;
  const confirmBtn = document.getElementById('btn-confirm-delete');
  confirmBtn.onclick = async () => {
    try {
      const res  = await fetch('/api/admin/categories/' + id, { method: 'DELETE', credentials: 'include' });
      const json = await res.json();
      closeModal('modal-delete');
      if (!json.success) { showToast('Lỗi: ' + json.message, 'error'); return; }
      showToast('Đã xóa danh mục.', 'success');
      loadCategories();
    } catch (e) {
      showToast('Không thể kết nối server', 'error');
    }
  };
  openModal('modal-delete');
}
