// Bài viết có dấu hiệu trùng lặp hoặc dùng AI
const FLAG_LEVEL = {
  thap: '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-green-50 text-green-700">Thấp</span>',
  vua:  '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800">Vừa</span>',
  cao:  '<span class="px-2 py-0.5 rounded-full text-xs font-semibold bg-red-50 text-error">Cao</span>',
};
async function loadWritingFlags() {
  const tbody = document.getElementById('wf-tbody');
  try {
    const json = await (await fetch('/api/admin/writing-flags', { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    if (!json.data.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-8 text-center text-sm text-on-surface-variant">Chưa có bài nào cần xem lại.</td></tr>';
      return;
    }
    tbody.innerHTML = json.data.map(r => {
      const top = r.integrity.matches?.[0];
      return `
        <tr class="hover:bg-surface-low/50">
          <td class="px-5 py-3"><p class="font-semibold">${esc(r.user_name)}</p><p class="text-xs text-on-surface-variant">${esc(r.user_email)}</p></td>
          <td class="px-4 py-3 text-on-surface-variant">${esc(r.prompt_title)}</td>
          <td class="px-4 py-3">${FLAG_LEVEL[r.integrity.similarity_level] || ''}${top ? `<span class="block text-xs text-on-surface-variant mt-1">${Number(top.percent)}% · ${esc(top.label)}</span>` : ''}</td>
          <td class="px-4 py-3">${FLAG_LEVEL[r.integrity.ai_likelihood] || ''}</td>
          <td class="px-4 py-3 text-xs text-on-surface-variant whitespace-nowrap">${new Date(r.created_at).toLocaleString('vi-VN')}</td>
          <td class="px-4 py-3"><button onclick="openWritingFlag(${r.id})" class="text-xs text-secondary font-semibold hover:underline">Xem bài</button></td>
        </tr>`;
    }).join('');
  } catch {
    tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-8 text-center text-sm text-error">Không tải được danh sách</td></tr>';
  }
}

async function openWritingFlag(id) {
  const body = document.getElementById('wf-body');
  body.innerHTML = '<p class="text-on-surface-variant">Đang tải...</p>';
  openModal('modal-writing-flag');
  try {
    const json = await (await fetch('/api/admin/writing/' + id, { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    const s = json.data;
    const it = s.integrity || {};
    document.getElementById('wf-title').textContent = s.prompt_title;
    document.getElementById('wf-sub').textContent = `${s.task_label} · ${s.word_count} từ · điểm ${s.overall_score ?? '–'}/${s.scale_max ?? '–'}`;
    body.innerHTML = `
      <div class="grid sm:grid-cols-2 gap-3">
        <div class="rounded-xl border border-outline-variant/40 p-3">
          <p class="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-1">Trùng lặp ${FLAG_LEVEL[it.similarity_level] || ''}</p>
          ${(it.matches || []).map(m => `<p><strong>${Number(m.percent)}%</strong> ${esc(m.label)}</p>`).join('') || '<p class="text-on-surface-variant">Không có</p>'}
          <p class="text-xs text-on-surface-variant mt-1">${it.web?.checked ? `Tra cứu web: ${(it.web.found || []).length} câu trùng` : `Chưa tra cứu web: ${esc(it.web?.reason || '')}`}</p>
        </div>
        <div class="rounded-xl border border-outline-variant/40 p-3">
          <p class="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-1">Dấu hiệu AI ${FLAG_LEVEL[it.ai_likelihood] || ''}</p>
          ${(it.ai_signals || []).map(x => `<p>• ${esc(x)}</p>`).join('')}
          ${it.note ? `<p class="text-on-surface-variant mt-1">${esc(it.note)}</p>` : ''}
        </div>
      </div>
      <div class="rounded-xl bg-surface-low p-4">
        <p class="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-2">Nội dung bài viết</p>
        <p class="leading-relaxed whitespace-pre-line">${esc(s.essay)}</p>
      </div>`;
  } catch (e) {
    body.innerHTML = `<p class="text-error">${esc(e.message || 'Không mở được bài viết')}</p>`;
  }
}

const WRITING_DEFAULTS = { ielts_task1: [150, 20], ielts_task2: [250, 40], toefl_discussion: [100, 10], toeic_opinion: [300, 30] };
const WP_STATUS = {
  active: '<span class="px-2 py-0.5 rounded-full text-xs font-semibold whitespace-nowrap bg-green-50 text-green-700">Công khai</span>',
  draft: '<span class="px-2 py-0.5 rounded-full text-xs font-semibold whitespace-nowrap bg-surface-low text-on-surface-variant">Nháp</span>',
};

async function loadWritingPrompts() {
  const tbody = document.getElementById('wp-tbody');
  try {
    const json = await (await fetch('/api/admin/writing-prompts', { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    const list = json.data;
    document.getElementById('wp-count').textContent = `${list.length} đề`;
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-10 text-center text-sm text-on-surface-variant">Chưa có đề nào. Nhấn "Thêm đề Writing" để tạo đề đầu tiên.</td></tr>';
      return;
    }
    tbody.innerHTML = list.map(p => `
      <tr class="hover:bg-surface-low/50 transition-colors">
        <td class="px-5 py-3.5"><p class="font-semibold text-on-surface">${esc(p.title)}</p>
          <p class="text-xs text-on-surface-variant line-clamp-1 max-w-xs">${esc(p.prompt_text)}</p></td>
        <td class="px-4 py-3.5 text-sm text-on-surface-variant">${esc(p.task_label)}</td>
        <td class="px-4 py-3.5 text-sm text-on-surface-variant">${p.min_words} từ<span class="block text-xs">${p.time_minutes ? p.time_minutes + ' phút' : 'Không giới hạn'}</span></td>
        <td class="px-4 py-3.5 text-sm text-on-surface-variant">${p.submissions ? `${p.submissions} bài<span class="block text-xs">điểm TB ${Number(p.avg_score)}/${p.scale_max}</span>` : '—'}</td>
        <td class="px-4 py-3.5">${WP_STATUS[p.status] || esc(p.status)}</td>
        <td class="px-4 py-3.5">
          <div class="flex items-center gap-3 whitespace-nowrap">
            <a href="writing-task.html?id=${p.id}" target="_blank" rel="noopener" class="text-xs text-secondary hover:underline">Xem thử</a>
            <button onclick="openWritingPromptModal(JSON.parse(this.dataset.prompt))" data-prompt="${esc(JSON.stringify(p))}"
              class="text-xs text-on-surface-variant hover:underline">Sửa</button>
            <button onclick="deleteWritingPrompt(${p.id}, this.dataset.title)" data-title="${esc(p.title)}"
              class="text-xs text-error hover:underline">Xóa</button>
          </div>
        </td>
      </tr>`).join('');
  } catch {
    tbody.innerHTML = '<tr><td colspan="6" class="px-5 py-10 text-center text-sm text-error">Không thể tải danh sách đề</td></tr>';
  }
}

function applyWritingDefaults() {
  const [words, minutes] = WRITING_DEFAULTS[document.getElementById('wp-task').value];
  document.getElementById('wp-min-words').placeholder = `Mặc định ${words}`;
  document.getElementById('wp-minutes').placeholder = `Mặc định ${minutes}`;
}
document.getElementById('wp-task').addEventListener('change', applyWritingDefaults);

function openWritingPromptModal(p = null) {
  document.getElementById('wp-modal-title').textContent = p ? 'Sửa đề Writing' : 'Thêm đề Writing';
  document.getElementById('wp-id').value = p?.id || '';
  document.getElementById('wp-task').value = p?.task_type || 'ielts_task2';
  document.getElementById('wp-status').value = p?.status || 'active';
  document.getElementById('wp-title').value = p?.title || '';
  document.getElementById('wp-text').value = p?.prompt_text || '';
  document.getElementById('wp-min-words').value = p?.min_words ?? '';
  document.getElementById('wp-minutes').value = p?.time_minutes ?? '';
  document.getElementById('wp-error').classList.add('hidden');
  applyWritingDefaults();
  openModal('modal-writing-prompt');
  document.getElementById('wp-title').focus();
}

async function saveWritingPrompt() {
  const id = document.getElementById('wp-id').value;
  const num = elId => { const v = document.getElementById(elId).value.trim(); return v === '' ? '' : Number(v); };
  const body = {
    task_type: document.getElementById('wp-task').value,
    status: document.getElementById('wp-status').value,
    title: document.getElementById('wp-title').value,
    prompt_text: document.getElementById('wp-text').value,
    min_words: num('wp-min-words'),
    time_minutes: num('wp-minutes'),
  };
  const btn = document.getElementById('wp-save');
  const errorEl = document.getElementById('wp-error');
  btn.disabled = true;
  try {
    const json = await (await fetch(id ? `/api/admin/writing-prompts/${id}` : '/api/admin/writing-prompts', {
      method: id ? 'PUT' : 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    })).json();
    if (!json.success) throw new Error(json.message);
    closeModal('modal-writing-prompt');
    showToast(id ? 'Đã lưu đề Writing' : 'Đã thêm đề Writing');
    loadWritingPrompts();
  } catch (e) {
    errorEl.textContent = e.message || 'Không lưu được đề';
    errorEl.classList.remove('hidden');
  } finally { btn.disabled = false; }
}

function deleteWritingPrompt(id, title) {
  confirmDelete(title);
  document.getElementById('btn-confirm-delete').onclick = async () => {
    closeModal('modal-delete');
    try {
      const json = await (await fetch(`/api/admin/writing-prompts/${id}`, { method: 'DELETE', credentials: 'include' })).json();
      if (!json.success) return showToast(json.message, 'error');
      showToast('Đã xóa đề');
      loadWritingPrompts();
    } catch { showToast('Không thể kết nối máy chủ', 'error'); }
  };
}
