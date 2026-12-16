// ── Tin nhắn liên hệ ──────────────────────────────────────
let _contactStatus = 'new';

document.querySelectorAll('#contact-filters [data-status]').forEach(btn =>
  btn.addEventListener('click', () => { _contactStatus = btn.dataset.status; loadContactMessages(); }));

function toggleContactReply(id) {
  const form = document.querySelector(`[data-reply-form="${id}"]`);
  form.classList.toggle('hidden');
  if (!form.classList.contains('hidden')) form.querySelector('textarea').focus();
}

async function sendContactReply(event, id) {
  event.preventDefault();
  const form = event.target;
  const btn = form.querySelector('button[type=submit]');
  btn.disabled = true;
  try {
    const json = await (await fetch(`/api/admin/contact-messages/${id}/reply`, {
      method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: form.querySelector('textarea').value }),
    })).json();
    if (!json.success) throw new Error(json.message);
    showToast('Đã gửi trả lời');
    loadContactMessages();
  } catch (e) {
    showToast(e.message || 'Không gửi được', 'error');
    btn.disabled = false;
  }
}

async function loadContactMessages() {
  document.querySelectorAll('#contact-filters [data-status]').forEach(btn => {
    const active = btn.dataset.status === _contactStatus;
    btn.classList.toggle('bg-white', active);
    btn.classList.toggle('shadow-sm', active);
    btn.classList.toggle('text-primary', active);
    btn.classList.toggle('text-on-surface-variant', !active);
  });
  const list = document.getElementById('contact-list');
  try {
    const json = await (await fetch('/api/admin/contact-messages' + (_contactStatus ? '?status=' + _contactStatus : ''), { credentials: 'include' })).json();
    if (!json.success) throw new Error(json.message);
    const { items, unread } = json.data;
    setContactBadge(unread);
    document.getElementById('contact-count').textContent = `${items.length} tin nhắn · ${unread} chưa xử lý`;
    if (!items.length) {
      list.innerHTML = '<p class="px-5 py-12 text-center text-sm text-on-surface-variant">Không có tin nhắn nào.</p>';
      return;
    }
    list.innerHTML = items.map(m => `
      <div class="px-5 py-4 ${m.status === 'new' ? '' : 'opacity-70'}">
        <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
          <p class="text-sm font-semibold text-on-surface">${esc(m.name)}</p>
          <span class="text-xs text-on-surface-variant select-all">${esc(m.email)}</span>
          <span class="px-2 py-0.5 rounded-full bg-surface-low text-[11px] font-semibold text-on-surface-variant">${esc(m.topic_label)}</span>
          ${m.user_id ? '<span class="px-2 py-0.5 rounded-full bg-blue-50 text-[11px] font-semibold text-secondary">Có tài khoản</span>' : ''}
          <span class="ml-auto text-xs text-on-surface-variant">${new Date(m.created_at).toLocaleString('vi-VN')}</span>
        </div>
        <p class="mt-2 text-sm text-on-surface whitespace-pre-line break-words">${esc(m.message)}</p>
        ${m.replies.length ? `
          <div class="mt-3 space-y-2 border-l-2 border-outline-variant/40 pl-3">
            ${m.replies.map(r => `
              <div class="rounded-xl px-3 py-2 text-sm ${r.is_staff ? 'bg-blue-50' : 'bg-surface-low'}">
                <p class="text-[11px] font-semibold ${r.is_staff ? 'text-secondary' : 'text-on-surface-variant'}">
                  ${r.is_staff ? `Trung tâm${r.author_name ? ' · ' + esc(r.author_name) : ''}` : esc(m.name) + ' hỏi thêm'} · ${new Date(r.created_at).toLocaleString('vi-VN')}
                </p>
                <p class="mt-0.5 whitespace-pre-line break-words text-on-surface">${esc(r.content)}</p>
              </div>`).join('')}
          </div>` : ''}
        <form class="hidden mt-3" data-reply-form="${m.id}" onsubmit="sendContactReply(event, ${m.id})">
          <textarea rows="3" maxlength="3000" required placeholder="Nhập câu trả lời cho ${esc(m.name)}..."
            class="w-full px-3 py-2 text-sm border border-outline-variant rounded-xl focus:outline-none focus:border-secondary resize-y"></textarea>
          <div class="mt-2 flex flex-wrap items-center gap-3">
            <button type="submit" class="px-4 py-1.5 bg-secondary text-white text-xs font-semibold rounded-lg hover:opacity-90 disabled:opacity-50">Gửi trả lời</button>
            <span class="text-xs text-on-surface-variant">${m.user_id ? 'Học viên thấy câu trả lời trên web, nhận thông báo qua chuông và email.' : 'Người này chưa có tài khoản, câu trả lời được gửi qua email.'}</span>
          </div>
        </form>
        <div class="mt-3 flex gap-3 text-xs font-semibold">
          <button type="button" onclick="toggleContactReply(${m.id})" class="text-secondary hover:underline">Trả lời</button>
          <button onclick="setContactStatus(${m.id}, '${m.status === 'new' ? 'done' : 'new'}')" class="${m.status === 'new' ? 'text-green-700' : 'text-on-surface-variant'} hover:underline">
            ${m.status === 'new' ? 'Đánh dấu đã xử lý' : 'Chuyển về chưa xử lý'}
          </button>
        </div>
      </div>`).join('');
  } catch (e) {
    list.innerHTML = `<p class="px-5 py-12 text-center text-sm text-error">${esc(e.message || 'Không tải được tin nhắn')}</p>`;
  }
}

async function setContactStatus(id, status) {
  try {
    await fetch('/api/admin/contact-messages/' + id, {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    });
  } catch {}
  loadContactMessages();
}
