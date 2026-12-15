const $ = id => document.getElementById(id);
// Thoát ký tự HTML trước khi chèn nội dung người dùng nhập vào trang (chống XSS)
const esc = v => String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');

function showAlert(msg, ok) {
  const el = $('contact-alert');
  el.textContent = msg;
  el.className = `text-sm px-4 py-3 rounded-xl ${ok ? 'bg-green-50 text-green-700' : 'bg-red-50 text-error'}`;
}

$('c-message').addEventListener('input', e => { $('c-count').textContent = e.target.value.length; });

// Máy chủ đã biết người dùng là ai: họ tên, email được điền sẵn và ẩn đi (templates/pages/contact.html)
const _loggedIn = $('contact-form').dataset.loggedIn === '1';

const STATUS = {
  new:  '<span class="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-800">Đang chờ trả lời</span>',
  done: '<span class="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-green-50 text-green-700">Đã trả lời</span>',
};

function ticketHtml(t) {
  const bubble = (who, text, time, staff) => `
    <div class="flex ${staff ? 'justify-start' : 'justify-end'}">
      <div class="max-w-[85%] rounded-2xl px-3.5 py-2 text-sm ${staff ? 'bg-white border border-outline-variant/50 rounded-bl-md' : 'bg-secondary text-white rounded-br-md'}">
        ${staff ? `<p class="text-[11px] font-semibold text-secondary">${who}</p>` : ''}
        <p class="whitespace-pre-line break-words">${esc(text)}</p>
        <p class="mt-0.5 text-[10px] ${staff ? 'text-on-surface-variant' : 'text-blue-100'} text-right">${new Date(time).toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' })}</p>
      </div>
    </div>`;
  return `
    <article id="ticket-${t.id}" class="bg-white rounded-2xl border border-outline-variant/40 p-5 scroll-mt-24">
      <div class="flex flex-wrap items-center gap-2 mb-3">
        <span class="text-xs font-semibold text-on-surface-variant">${esc(t.topic_label)}</span>
        ${STATUS[t.status] || ''}
        <span class="ml-auto text-xs text-on-surface-variant">${new Date(t.created_at).toLocaleDateString('vi-VN')}</span>
      </div>
      <div class="space-y-2 bg-surface-low rounded-xl p-3">
        ${bubble('Bạn', t.message, t.created_at, false)}
        ${t.replies.map(r => bubble(r.is_staff ? 'Trung tâm EngPro' : 'Bạn', r.content, r.created_at, r.is_staff)).join('')}
      </div>
      <form class="mt-3 flex flex-col sm:flex-row gap-2" onsubmit="followUp(event, ${t.id})">
        <label for="fu-${t.id}" class="sr-only">Hỏi thêm</label>
        <textarea id="fu-${t.id}" rows="1" maxlength="3000" required placeholder="Nhập tin nhắn..."
          class="flex-1 px-3 py-2 text-sm border border-outline-variant rounded-xl focus:outline-none focus:border-secondary resize-y"></textarea>
        <button type="submit" class="self-end px-4 py-2 bg-secondary text-white text-sm font-semibold rounded-xl hover:opacity-90 disabled:opacity-50">Gửi</button>
      </form>
    </article>`;
}

// Hiện hoặc thu gọn khung gửi yêu cầu mới (chỉ áp dụng khi đã đăng nhập và có cuộc trò chuyện)
function toggleCompose(show) {
  $('compose').classList.toggle('hidden', !show);
  $('btn-new-ticket').classList.toggle('hidden', show);
  if (show && $('ticket-list').children.length) {
    $('compose').scrollIntoView({ behavior: 'smooth', block: 'start' });
    $('c-message').focus();
  }
}

async function loadTickets() {
  try {
    const json = await (await fetch('/api/user/contact-messages', { credentials: 'include' })).json();
    if (!json.success) return;
    $('my-tickets').classList.toggle('hidden', !json.data.length);
    $('ticket-list').innerHTML = json.data.map(ticketHtml).join('');
    toggleCompose(!json.data.length);   // đã có cuộc trò chuyện thì phần chat là chính, form thu gọn
    // Mở từ thông báo: contact.html#ticket-12
    const target = location.hash && document.querySelector(location.hash);
    if (target) {
      target.classList.add('ring-2', 'ring-secondary');
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  } catch {}
}

async function followUp(event, id) {
  event.preventDefault();
  const form = event.target;
  const btn = form.querySelector('button');
  btn.disabled = true;
  try {
    const json = await (await fetch(`/api/user/contact-messages/${id}/reply`, {
      method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: form.querySelector('textarea').value }),
    })).json();
    if (!json.success) throw new Error(json.message);
    loadTickets();
  } catch (e) {
    alert(e.message || 'Không gửi được');
    btn.disabled = false;
  }
}

$('contact-form').addEventListener('submit', async e => {
  e.preventDefault();
  const body = {
    name: $('c-name').value.trim(), email: $('c-email').value.trim(), topic: $('c-topic').value,
    message: $('c-message').value.trim(), website: $('c-website').value,
  };
  if (!body.name) return showAlert('Vui lòng nhập họ tên', false);
  if (!/^\S+@\S+\.\S+$/.test(body.email)) return showAlert('Email không hợp lệ', false);
  if (body.message.length < 10) return showAlert('Nội dung cần ít nhất 10 ký tự', false);
  const btn = $('c-submit');
  btn.disabled = true; btn.textContent = 'Đang gửi...';
  try {
    const json = await (await fetch('/api/contact', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })).json();
    if (!json.success) return showAlert(json.message || 'Gửi thất bại', false);
    showAlert(_loggedIn
      ? 'Đã gửi tin nhắn. Câu trả lời sẽ hiện ở mục Tin nhắn của tôi bên dưới và gửi kèm qua email ' + body.email + '.'
      : 'Đã gửi tin nhắn. Trung tâm sẽ trả lời qua email ' + body.email + '.', true);
    $('c-message').value = ''; $('c-count').textContent = '0';
    if (_loggedIn) {
      // Yêu cầu vừa gửi nằm đầu danh sách trò chuyện, cuộn tới đó để thấy ngay
      await loadTickets();
      const first = $('ticket-list').firstElementChild;
      if (first) {
        first.classList.add('ring-2', 'ring-secondary');
        first.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  } catch {
    showAlert('Không thể kết nối server', false);
  } finally {
    btn.disabled = false; btn.textContent = 'Gửi tin nhắn';
  }
});

if (_loggedIn) loadTickets();
