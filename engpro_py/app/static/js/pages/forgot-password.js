let _email = '';
let _code = '';
let _cooldownTimer = null;

async function api(path, body) {
  const res = await fetch(path, {
    method: 'POST', credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const json = await res.json().catch(() => ({ success: false, message: 'Phản hồi không hợp lệ' }));
  if (!json.success) throw new Error(json.message || 'Có lỗi xảy ra');
  return json.data;
}

function showAlert(msg, type = 'error') {
  const box = document.getElementById('alert');
  const styles = { error: 'bg-red-50 border border-red-200 text-error', success: 'bg-green-50 border border-green-200 text-green-700' };
  box.className = `mb-5 rounded-xl px-4 py-3 flex items-start gap-2 text-xs font-medium ${styles[type]}`;
  document.getElementById('alert-icon').textContent = type === 'error' ? 'error' : 'check_circle';
  document.getElementById('alert-msg').textContent = msg;
}
const hideAlert = () => document.getElementById('alert').classList.add('hidden');

function goStep(n) {
  [1, 2, 3, 4].forEach(i => document.getElementById('step-' + i).classList.toggle('hidden', i !== n));
  document.querySelectorAll('[data-step-dot]').forEach(dot => {
    const i = Number(dot.dataset.stepDot);
    const badge = dot.firstElementChild;
    const done = i < n, current = i === n;
    dot.className = `flex items-center gap-1.5 ${current || done ? 'text-primary' : 'text-on-surface-variant'}`;
    badge.className = `w-6 h-6 rounded-full flex items-center justify-center ${done ? 'bg-green-600 text-white' : current ? 'bg-primary text-white' : 'bg-surface-low'}`;
    badge.innerHTML = done ? '<span class="material-symbols-outlined text-sm">check</span>' : String(i);
  });
  hideAlert();
  const focus = { 1: 'email', 2: 'code', 3: 'pwd-new' }[n];
  if (focus) document.getElementById(focus).focus();
}

function setBusy(id, busy, label) {
  const btn = document.getElementById(id);
  if (!btn.dataset.label) btn.dataset.label = btn.textContent.trim();
  btn.disabled = busy;
  btn.textContent = busy ? label : btn.dataset.label;
}

function startCooldown(seconds) {
  const btn = document.getElementById('btn-resend');
  clearInterval(_cooldownTimer);
  let left = seconds;
  const tick = () => {
    btn.disabled = left > 0;
    btn.textContent = left > 0 ? `Gửi lại mã sau ${left}s` : 'Gửi lại mã';
    if (left-- <= 0) clearInterval(_cooldownTimer);
  };
  tick();
  _cooldownTimer = setInterval(tick, 1000);
}

// ── Bước 1 ──
async function sendCode(e) {
  e.preventDefault();
  const email = document.getElementById('email').value.trim().toLowerCase();
  setBusy('btn-send', true, 'Đang gửi...');
  try {
    const data = await api('/api/auth/password/forgot', { email });
    _email = email;
    document.getElementById('sent-to').textContent = email;
    document.getElementById('code-minutes').textContent = data.minutes;
    document.getElementById('code').value = '';
    goStep(2);
    showAlert(data.message, 'success');
    startCooldown(data.cooldown);
  } catch (err) {
    showAlert(err.message);
  } finally {
    setBusy('btn-send', false);
  }
}

async function resendCode() {
  try {
    const data = await api('/api/auth/password/forgot', { email: _email });
    showAlert('Đã gửi lại mã. ' + data.message, 'success');
    startCooldown(data.cooldown);
  } catch (err) {
    showAlert(err.message);
  }
}

// ── Bước 2 ──
async function verifyCode(e) {
  e.preventDefault();
  const code = document.getElementById('code').value.replace(/\s/g, '');
  if (!/^\d{6}$/.test(code)) return showAlert('Mã gồm 6 chữ số');
  setBusy('btn-verify', true, 'Đang kiểm tra...');
  try {
    await api('/api/auth/password/verify', { email: _email, code });
    _code = code;
    goStep(3);
    validatePasswords();
  } catch (err) {
    showAlert(err.message);
    document.getElementById('code').select();
  } finally {
    setBusy('btn-verify', false);
  }
}

// ── Bước 3 ──
function toggleVisible(id, btn) {
  const input = document.getElementById(id);
  const show = input.type === 'password';
  input.type = show ? 'text' : 'password';
  btn.firstElementChild.textContent = show ? 'visibility_off' : 'visibility';
  btn.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
}

function validatePasswords() {
  const nw = document.getElementById('pwd-new').value;
  const cfm = document.getElementById('pwd-cfm').value;
  const rules = {
    length: nw.length >= 8 && new TextEncoder().encode(nw).length <= 72,
    match: !!nw && nw === cfm,
  };
  document.querySelectorAll('#pwd-rules [data-rule]').forEach(li => {
    const pass = rules[li.dataset.rule];
    li.classList.toggle('text-green-700', pass);
    li.classList.toggle('text-on-surface-variant', !pass);
    li.firstElementChild.textContent = pass ? 'check' : 'close';
  });
  document.getElementById('btn-reset').disabled = !(rules.length && rules.match);
}

async function resetPassword(e) {
  e.preventDefault();
  setBusy('btn-reset', true, 'Đang lưu...');
  try {
    await api('/api/auth/password/reset', { email: _email, code: _code, new_password: document.getElementById('pwd-new').value });
    document.getElementById('login-link').href = 'login.html?email=' + encodeURIComponent(_email);
    goStep(4);
  } catch (err) {
    showAlert(err.message);
    // Mã hết hạn hoặc bị khóa thì phải xin mã mới
    if (/mã mới|hết hạn/i.test(err.message)) { goStep(1); showAlert(err.message); }
  } finally {
    setBusy('btn-reset', false);
    validatePasswords();
  }
}

// ── Khởi động ──
const params = new URLSearchParams(location.search);
if (params.get('email')) document.getElementById('email').value = params.get('email');
goStep(1);
fetch('/api/auth/mail-status').then(r => r.json()).then(json => {
  if (json.success && !json.data.configured) document.getElementById('dev-mail-note').classList.remove('hidden');
}).catch(() => {});
