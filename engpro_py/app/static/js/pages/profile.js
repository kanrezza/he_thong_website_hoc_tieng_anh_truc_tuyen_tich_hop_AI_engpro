// Giá trị ban đầu của các ô và công tắc do máy chủ điền sẵn (templates/pages/profile.html).
// Riêng ngôn ngữ giao diện theo lựa chọn đang dùng trên máy này.
document.getElementById('ui-language').value = window.EngProI18n?.lang || 'vi';

// ── Xác nhận email ───────────────────────────────────────
let _emailCooldown = null;

function setEmailVerified(verified) {
  document.getElementById('email-verified').classList.toggle('hidden', !verified);
  document.getElementById('email-unverified').classList.toggle('hidden', verified);
}

function emailCodeMsg(msg, ok) {
  const el = document.getElementById('email-code-msg');
  el.textContent = msg;
  el.className = `mt-1.5 ${ok ? 'text-green-700' : 'text-error'}`;
}

function emailCooldown(seconds) {
  const btn = document.getElementById('btn-email-code');
  clearInterval(_emailCooldown);
  let left = seconds;
  const tick = () => {
    btn.disabled = left > 0;
    btn.textContent = left > 0 ? `Gửi lại sau ${left}s` : 'Gửi lại mã';
    if (left-- <= 0) clearInterval(_emailCooldown);
  };
  tick();
  _emailCooldown = setInterval(tick, 1000);
}

async function sendEmailCode() {
  try {
    const res = await fetch('/api/user/email/send-code', { method: 'POST', credentials: 'include' });
    const json = await res.json();
    document.getElementById('email-code-box').classList.remove('hidden');
    if (!json.success) {
      emailCodeMsg(json.message, false);
      if (json.data?.wait_seconds && json.data.wait_seconds <= 60) emailCooldown(json.data.wait_seconds);
      return;
    }
    emailCodeMsg(`Đã gửi mã tới ${document.getElementById('f-email').value}, mã có hiệu lực ${json.data.minutes} phút.`, true);
    emailCooldown(json.data.cooldown);
    document.getElementById('email-code').focus();
  } catch { emailCodeMsg('Không thể kết nối server', false); }
}

async function verifyEmailCode() {
  const code = document.getElementById('email-code').value.trim();
  if (!/^\d{6}$/.test(code)) return emailCodeMsg('Mã gồm 6 chữ số', false);
  try {
    const json = await (await fetch('/api/user/email/verify', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code }),
    })).json();
    if (!json.success) return emailCodeMsg(json.message, false);
    clearInterval(_emailCooldown);
    setEmailVerified(true);
  } catch { emailCodeMsg('Không thể kết nối server', false); }
}

function showMsg(id, msg, ok) {
  const el = document.getElementById(id);
  el.textContent = msg;
  el.className = `mb-3 text-sm px-3 py-2 rounded-xl ${ok ? 'bg-green-50 text-green-700' : 'bg-red-50 text-error'}`;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 4000);
}

async function saveInfo() {
  const name  = document.getElementById('f-name').value.trim();
  const phone = document.getElementById('f-phone').value.trim();
  if (!name) return showMsg('info-msg', 'Tên không được để trống', false);
  try {
    const res  = await fetch('/api/user/profile', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, phone }),
    });
    const json = await res.json();
    if (json.success) {
      document.getElementById('p-name').textContent    = name;
      document.getElementById('p-initial').textContent = name.charAt(0).toUpperCase();
      showMsg('info-msg', 'Cập nhật thành công', true);
    } else showMsg('info-msg', json.message || 'Thất bại', false);
  } catch { showMsg('info-msg', 'Không thể kết nối server', false); }
}

// ── Ảnh đại diện ─────────────────────────────────────────
function setAvatar(avatar) {
  const img = document.getElementById('p-avatar');
  if (avatar) img.src = '/' + avatar;
  img.classList.toggle('hidden', !avatar);
  document.getElementById('p-initial').classList.toggle('hidden', !!avatar);
  document.getElementById('avatar-remove').classList.toggle('hidden', !avatar);
}

function showAvatarMsg(msg, ok) {
  const el = document.getElementById('avatar-msg');
  el.textContent = msg;
  el.className = `text-xs mt-1 ${ok ? 'text-green-700' : 'text-error'}`;
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.add('hidden'), 4000);
}

function pickAvatar() {
  document.getElementById('avatar-file').click();
}

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload  = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('Không đọc được ảnh này')); };
    img.src = url;
  });
}

// Cắt phần vuông ở giữa ảnh và thu nhỏ còn 256×256 để file gửi lên nhẹ, hiển thị tròn không bị méo
async function toSquareAvatar(file, size = 256) {
  const img  = await loadImage(file);
  const side = Math.min(img.naturalWidth, img.naturalHeight);
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#ffffff'; // ảnh PNG trong suốt sẽ có nền trắng khi chuyển sang JPG
  ctx.fillRect(0, 0, size, size);
  ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, size, size);
  return new Promise((resolve, reject) =>
    canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('Không xử lý được ảnh')), 'image/jpeg', 0.9));
}

async function onAvatarPicked(input) {
  const file = input.files[0];
  input.value = '';
  if (!file) return;
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) return showAvatarMsg('Chỉ chấp nhận ảnh JPG, PNG hoặc WebP', false);
  if (file.size > 10 * 1024 * 1024) return showAvatarMsg('Ảnh quá lớn, tối đa 10 MB', false);
  try {
    const form = new FormData();
    form.append('avatar', await toSquareAvatar(file), 'avatar.jpg');
    showAvatarMsg('Đang tải ảnh lên...', true);
    const res  = await fetch('/api/user/avatar', { method: 'POST', credentials: 'include', body: form });
    const json = await res.json();
    if (!json.success) return showAvatarMsg(json.message || 'Tải ảnh thất bại', false);
    setAvatar(json.data.avatar);
    showAvatarMsg('Đã đổi ảnh đại diện', true);
  } catch (e) {
    showAvatarMsg(e.message || 'Không thể kết nối server', false);
  }
}

async function removeAvatar() {
  if (!confirm('Gỡ ảnh đại diện?')) return;
  try {
    const json = await (await fetch('/api/user/avatar', { method: 'DELETE', credentials: 'include' })).json();
    if (!json.success) return showAvatarMsg(json.message || 'Gỡ ảnh thất bại', false);
    setAvatar(null);
    showAvatarMsg('Đã gỡ ảnh đại diện', true);
  } catch { showAvatarMsg('Không thể kết nối server', false); }
}

// ── Công tắc bật/tắt ─────────────────────────────────────
function setSwitch(el, on) {
  el.setAttribute('aria-checked', String(on));
  el.classList.toggle('bg-secondary', on);
  el.classList.toggle('bg-outline-variant', !on);
  el.firstElementChild.classList.toggle('translate-x-5', on);
}
const switchOn = el => el.getAttribute('aria-checked') === 'true';

function copyText(text, btn) {
  navigator.clipboard.writeText(text).then(() => {
    const orig = btn.textContent;
    btn.textContent = 'Đã sao chép';
    setTimeout(() => { btn.textContent = orig; }, 1500);
  });
}

// ── Âm thanh chúc mừng ───────────────────────────────────
async function toggleSound() {
  const el = document.getElementById('sound-toggle');
  const on = !switchOn(el);
  setSwitch(el, on);
  try {
    const json = await (await fetch('/api/user/settings', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sound_effects: on }),
    })).json();
    if (!json.success) throw new Error();
    EngProSound.setEnabled(on);
    if (on) EngProSound.preview();
  } catch { setSwitch(el, !on); }
}

async function toggleReminders() {
  const el = document.getElementById('reminder-toggle');
  const on = !switchOn(el);
  setSwitch(el, on);
  try {
    const json = await (await fetch('/api/user/settings', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email_reminders: on }),
    })).json();
    if (!json.success) throw new Error();
  } catch { setSwitch(el, !on); }
}

// Ngôn ngữ giao diện: sang English thì dịch ngay, về tiếng Việt thì tải lại trang; lưu cả vào tài khoản
function saveUiLanguage() {
  window.EngProI18n?.setLang(document.getElementById('ui-language').value);
}

// Trợ lý AI trả lời bằng tiếng Anh (bật) hay tiếng Việt (tắt)
async function toggleAiEnglish() {
  const el = document.getElementById('ai-english-toggle');
  const msg = document.getElementById('ai-language-msg');
  const on = !switchOn(el);
  setSwitch(el, on);
  msg.classList.add('hidden');
  try {
    const json = await (await fetch('/api/user/settings', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ai_language: on ? 'en' : 'vi' }),
    })).json();
    if (!json.success) throw new Error(json.message);
  } catch (e) {
    setSwitch(el, !on);
    msg.textContent = e.message || 'Không lưu được';
    msg.classList.remove('hidden');
  }
}


async function logoutOtherDevices() {
  if (!confirm('Đăng xuất tài khoản khỏi tất cả thiết bị khác?')) return;
  const btn = document.getElementById('btn-logout-others');
  const msg = document.getElementById('sessions-msg');
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/user/sessions/logout-others', { method: 'POST', credentials: 'include' })).json();
    msg.textContent = json.success ? 'Đã đăng xuất khỏi các thiết bị khác.' : (json.message || 'Không thực hiện được');
    msg.className = `mt-2 text-sm ${json.success ? 'text-green-700' : 'text-error'}`;
  } catch {
    msg.textContent = 'Không thể kết nối server';
    msg.className = 'mt-2 text-sm text-error';
  }
  btn.disabled = false;
}

// ── Đổi mật khẩu ─────────────────────────────────────────
function togglePasswordVisible(id, btn) {
  const input = document.getElementById(id);
  const show = input.type === 'password';
  input.type = show ? 'text' : 'password';
  btn.firstElementChild.textContent = show ? 'visibility_off' : 'visibility';
  btn.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
}

function validatePasswordForm() {
  const cur = document.getElementById('pwd-cur').value;
  const nw  = document.getElementById('pwd-new').value;
  const cfm = document.getElementById('pwd-cfm').value;
  const bytes = new TextEncoder().encode(nw).length; // bcrypt giới hạn 72 byte
  const rules = {
    length:    nw.length >= 8 && bytes <= 72,
    different: !!nw && nw !== cur,
    match:     !!nw && nw === cfm,
  };
  document.querySelectorAll('#pwd-rules [data-rule]').forEach(li => {
    const pass = rules[li.dataset.rule];
    li.classList.toggle('text-green-700', pass);
    li.classList.toggle('text-on-surface-variant', !pass);
    li.firstElementChild.textContent = pass ? 'check' : 'close';
    li.firstElementChild.classList.toggle('text-error', !pass);
  });
  const code = document.getElementById('pwd-code').value.trim();
  document.getElementById('btn-change-pwd').disabled = !(cur && Object.values(rules).every(Boolean) && /^\d{6}$/.test(code));
}

// Mã xác nhận đổi mật khẩu: gửi về email đăng ký, 60 giây mới gửi lại được
let _pwdCodeCooldown = null;
function pwdCodeMsg(msg, ok) {
  const el = document.getElementById('pwd-code-msg');
  el.textContent = msg;
  el.className = `mt-1.5 text-xs ${ok === null ? 'text-on-surface-variant' : ok ? 'text-green-700' : 'text-error'}`;
}

function pwdCodeCooldown(seconds) {
  const btn = document.getElementById('btn-pwd-code');
  clearInterval(_pwdCodeCooldown);
  let left = seconds;
  const tick = () => {
    btn.disabled = left > 0;
    btn.textContent = left > 0 ? `Gửi lại sau ${left}s` : 'Gửi lại mã';
    if (left-- <= 0) clearInterval(_pwdCodeCooldown);
  };
  tick();
  _pwdCodeCooldown = setInterval(tick, 1000);
}

async function sendPasswordCode() {
  const btn = document.getElementById('btn-pwd-code');
  btn.disabled = true;
  try {
    const res = await fetch('/api/user/password/send-code', { method: 'POST', credentials: 'include' });
    const json = await res.json();
    if (!json.success) {
      pwdCodeMsg(json.message || 'Không gửi được mã', false);
      if (json.data?.wait_seconds && json.data.wait_seconds <= 60) pwdCodeCooldown(json.data.wait_seconds);
      else btn.disabled = false;
      return;
    }
    pwdCodeMsg(`Đã gửi mã tới ${json.data.email}, mã có hiệu lực ${json.data.minutes} phút.`, true);
    pwdCodeCooldown(json.data.cooldown);
    document.getElementById('pwd-code').focus();
  } catch {
    pwdCodeMsg('Không thể kết nối server', false);
    btn.disabled = false;
  }
}

async function changePassword() {
  const cur = document.getElementById('pwd-cur').value;
  const nw  = document.getElementById('pwd-new').value;
  const btn = document.getElementById('btn-change-pwd');
  btn.disabled = true;
  try {
    const res  = await fetch('/api/user/password', {
      method: 'PUT', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ current_password: cur, new_password: nw, code: document.getElementById('pwd-code').value.trim() }),
    });
    const json = await res.json();
    if (json.success) {
      ['pwd-cur','pwd-new','pwd-cfm','pwd-code'].forEach(id => document.getElementById(id).value = '');
      clearInterval(_pwdCodeCooldown);
      pwdCodeMsg('Mã 6 số sẽ được gửi tới email bạn dùng để đăng ký tài khoản.', null);
      document.getElementById('btn-pwd-code').disabled = false;
      document.getElementById('btn-pwd-code').textContent = 'Gửi mã';
      showMsg('pwd-msg', 'Đổi mật khẩu thành công', true);
    } else showMsg('pwd-msg', json.message || 'Thất bại', false);
  } catch { showMsg('pwd-msg', 'Không thể kết nối server', false); }
  validatePasswordForm();
}

// ── Xác thực 2 lớp ───────────────────────────────────────
let _recoveryCodes = [];

function setTwofaState(enabled, codesLeft) {
  setSwitch(document.getElementById('twofa-toggle'), enabled);
  const status = document.getElementById('twofa-status');
  status.classList.toggle('hidden', !enabled);
  status.textContent = enabled ? `Đang bật · còn ${codesLeft ?? 0} mã dự phòng` : '';
}

async function onTwofaToggle() {
  const toggle = document.getElementById('twofa-toggle');
  ['twofa-setup', 'twofa-disable', 'twofa-codes'].forEach(id => document.getElementById(id).classList.add('hidden'));
  if (switchOn(toggle)) {
    document.getElementById('twofa-disable').classList.remove('hidden');
    document.getElementById('twofa-disable-pwd').focus();
    return;
  }
  try {
    const json = await (await fetch('/api/user/2fa/setup', { method: 'POST', credentials: 'include' })).json();
    if (!json.success) return alert(json.message || 'Không bắt đầu được thiết lập');
    document.getElementById('twofa-qr').src = json.data.qr;
    document.getElementById('twofa-secret').textContent = json.data.secret;
    document.getElementById('twofa-code').value = '';
    document.getElementById('twofa-setup-err').classList.add('hidden');
    document.getElementById('twofa-setup').classList.remove('hidden');
    document.getElementById('twofa-code').focus();
  } catch { alert('Không thể kết nối server'); }
}

function cancelTwofaSetup() {
  document.getElementById('twofa-setup').classList.add('hidden');
}

async function enableTwofa() {
  const errEl = document.getElementById('twofa-setup-err');
  const code = document.getElementById('twofa-code').value.trim();
  if (!/^\d{6}$/.test(code)) { errEl.textContent = 'Nhập đủ 6 chữ số'; errEl.classList.remove('hidden'); return; }
  try {
    const json = await (await fetch('/api/user/2fa/enable', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code }),
    })).json();
    if (!json.success) { errEl.textContent = json.message; errEl.classList.remove('hidden'); return; }
    _recoveryCodes = json.data.recovery_codes;
    document.getElementById('twofa-setup').classList.add('hidden');
    document.getElementById('twofa-code-list').innerHTML = _recoveryCodes
      .map(c => `<span class="px-3 py-2 bg-surface-low rounded-lg text-center">${c}</span>`).join('');
    document.getElementById('twofa-codes').classList.remove('hidden');
    setTwofaState(true, _recoveryCodes.length);
  } catch { errEl.textContent = 'Không thể kết nối server'; errEl.classList.remove('hidden'); }
}

async function disableTwofa() {
  const errEl = document.getElementById('twofa-disable-err');
  try {
    const json = await (await fetch('/api/user/2fa/disable', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password: document.getElementById('twofa-disable-pwd').value }),
    })).json();
    if (!json.success) { errEl.textContent = json.message; errEl.classList.remove('hidden'); return; }
    document.getElementById('twofa-disable-pwd').value = '';
    document.getElementById('twofa-disable').classList.add('hidden');
    errEl.classList.add('hidden');
    setTwofaState(false);
  } catch { errEl.textContent = 'Không thể kết nối server'; errEl.classList.remove('hidden'); }
}

// ── Xóa tài khoản ────────────────────────────────────────
function updateDeleteButton() {
  document.getElementById('btn-delete-account').disabled =
    !(document.getElementById('delete-pwd').value && document.getElementById('delete-ack').checked);
}

async function deleteAccount() {
  const errEl = document.getElementById('delete-err');
  const btn = document.getElementById('btn-delete-account');
  btn.disabled = true;
  try {
    const json = await (await fetch('/api/user/account', {
      method: 'DELETE', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password: document.getElementById('delete-pwd').value }),
    })).json();
    if (!json.success) { errEl.textContent = json.message; errEl.classList.remove('hidden'); updateDeleteButton(); return; }
    sessionStorage.removeItem('engpro_user');
    alert('Tài khoản của bạn đã được xóa.');
    window.location.href = '/index.html';
  } catch { errEl.textContent = 'Không thể kết nối server'; errEl.classList.remove('hidden'); updateDeleteButton(); }
}

validatePasswordForm();
