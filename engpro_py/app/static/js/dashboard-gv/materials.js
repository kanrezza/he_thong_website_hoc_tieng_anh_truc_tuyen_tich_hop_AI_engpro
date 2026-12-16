// ── GV Materials ──────────────────────────────────────────
async function loadGVMaterials() {
  const grid = document.getElementById('materials-grid');
  grid.innerHTML = '<p class="text-sm text-on-surface-variant text-center py-8">Đang tải...</p>';
  try {
    const res  = await fetch('/api/gv/materials', { credentials: 'include' });
    const json = await res.json();
    if (!json.success) return;
    _allMaterials = json.data;
    // populate filter
    const sel = document.getElementById('mat-filter-course');
    const seen = new Set();
    sel.innerHTML = '<option value="">Tất cả khóa học</option>';
    _allMaterials.forEach(m => {
      if (m.course_id && !seen.has(m.course_id)) {
        seen.add(m.course_id);
        sel.innerHTML += `<option value="${m.course_id}">${esc(m.course_title || m.course_id)}</option>`;
      }
    });
    renderGVMaterials(_allMaterials);
  } catch { grid.innerHTML = '<p class="text-sm text-error text-center py-8">Không thể tải dữ liệu</p>'; }
}

function filterGVMaterials() {
  const cid = document.getElementById('mat-filter-course').value;
  renderGVMaterials(cid ? _allMaterials.filter(m => String(m.course_id) === cid) : _allMaterials);
}

function renderGVMaterials(list) {
  const grid   = document.getElementById('materials-grid');
  const countEl = document.getElementById('material-count-label');
  if (countEl) countEl.textContent = list.length + ' tài liệu';
  if (!list.length) {
    grid.innerHTML = '<p class="text-sm text-on-surface-variant text-center py-8">Chưa có tài liệu nào.</p>';
    return;
  }
  grid.innerHTML = '<div class="grid gap-3 sm:grid-cols-2">' + list.map(m => {
    const size = m.filesize ? (m.filesize > 1048576 ? (m.filesize/1048576).toFixed(1)+'MB' : Math.ceil(m.filesize/1024)+'KB') : '';
    return `
    <div class="bg-white rounded-xl border border-outline-variant/40 p-4 flex items-start gap-3">
      <div class="flex-grow min-w-0">
        <p class="text-sm font-semibold text-on-surface truncate">${esc(m.filename || '—')}</p>
        <p class="text-xs text-on-surface-variant mt-0.5">${esc(m.course_title || '')} ${m.lecture_title ? '› ' + esc(m.lecture_title) : ''} ${size ? '· '+size : ''}</p>
        ${m.description ? `<p class="text-xs text-on-surface-variant mt-0.5 italic">${esc(m.description)}</p>` : ''}
      </div>
      <button onclick="deleteGVMaterial(${m.id})" class="shrink-0 text-xs text-error hover:underline">Xóa</button>
    </div>`;
  }).join('') + '</div>';
}

async function submitGVMaterial() {
  const fileInput = document.getElementById('mat-file');
  const courseId  = document.getElementById('material-course-select').value;
  const lectureId = document.getElementById('material-lecture-select').value;
  const desc      = document.getElementById('mat-desc').value.trim();
  const errEl     = document.getElementById('mat-err');

  if (!fileInput.files.length) { errEl.textContent = 'Vui lòng chọn tệp.';         errEl.classList.remove('hidden'); return; }
  if (!courseId)               { errEl.textContent = 'Vui lòng chọn khóa học.';     errEl.classList.remove('hidden'); return; }
  if (!lectureId)              { errEl.textContent = 'Vui lòng chọn bài giảng.';    errEl.classList.remove('hidden'); return; }
  errEl.classList.add('hidden');

  const btn = document.getElementById('btn-submit-material');
  btn.disabled = true; btn.textContent = 'Đang tải lên...';

  const fd = new FormData();
  fd.append('file', fileInput.files[0]);
  fd.append('course_id', courseId);
  fd.append('lecture_id', lectureId);
  if (desc) fd.append('description', desc);

  try {
    const res  = await fetch('/api/gv/materials', { method: 'POST', credentials: 'include', body: fd });
    const json = await res.json();
    if (!json.success) { errEl.textContent = json.message || 'Thất bại.'; errEl.classList.remove('hidden'); return; }
    closeModal('modal-material');
    fileInput.value = '';
    document.getElementById('mat-filename').textContent = 'Nhấn để chọn tệp';
    document.getElementById('mat-desc').value = '';
    showToast('Tài liệu đã được tải lên!', 'success');
    loadGVMaterials();
    refreshCourseEditor();
  } catch { errEl.textContent = 'Không thể kết nối server.'; errEl.classList.remove('hidden'); }
  finally { btn.disabled = false; btn.textContent = 'Tải lên'; }
}

async function deleteGVMaterial(id) {
  if (!confirm('Xóa tài liệu này?')) return;
  try {
    const json = await (await fetch('/api/gv/materials/' + id, { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) { showToast(json.message || 'Không xóa được tài liệu', 'error'); return; }
    showToast('Đã xóa tài liệu', 'success');
    loadGVMaterials();
    refreshCourseEditor();
  } catch { showToast('Không thể kết nối server.', 'error'); }
}
