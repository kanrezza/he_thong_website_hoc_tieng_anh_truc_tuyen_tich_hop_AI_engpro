async function handleLogin(e) {
  e.preventDefault();
  const email    = document.getElementById('email').value.trim().toLowerCase();
  const password = document.getElementById('password').value;

  // Loading state
  const btn = document.getElementById('submit-btn');
  btn.innerHTML = '<span class="material-symbols-outlined text-base animate-spin">sync</span> Đang đăng nhập...';
  btn.disabled = true;
  hideError();

  try {
    const res  = await fetch('/api/auth/login', {
      method:      'POST',
      headers:     { 'Content-Type': 'application/json' },
      credentials: 'include',
      body:        JSON.stringify({ email, password }),
    });
    const json = await res.json();

    if (!json.success) {
      showError(json.message || 'Email hoặc mật khẩu không đúng');
      resetBtn();
      return;
    }

    if (json.data.requires_2fa) {
      resetBtn();
      showTwofaStep(true);
      return;
    }
    finishLogin(json.data);

  } catch (err) {
    showError('Không thể kết nối đến máy chủ. Vui lòng kiểm tra mạng rồi thử lại.');
    resetBtn();
  }
}

function finishLogin(data) {
  // Lưu thông tin user để UI sử dụng
  sessionStorage.setItem('engpro_user', JSON.stringify(data.user));
  if (data.recovery_codes_left !== undefined) {
    alert(`Bạn vừa dùng một mã dự phòng, còn lại ${data.recovery_codes_left} mã. Có thể tạo lại mã bằng cách tắt rồi bật xác thực 2 lớp trong Cài đặt tài khoản.`);
  }
  // ?next=trang.html: quay lại trang đang dở sau khi đăng nhập (chỉ nhận trang trong thư mục pages)
  const next = new URLSearchParams(location.search).get('next');
  window.location.href = next && /^[a-z0-9-]+\.html(\?[^#]*)?$/i.test(next) ? next : data.redirect;
}

// ── Xác thực 2 lớp ─────────────────────────────────────
let recoveryMode = false;

function showTwofaStep(show) {
  document.getElementById('login-form').classList.toggle('hidden', show);
  document.getElementById('twofa-form').classList.toggle('hidden', !show);
  document.getElementById('register-link').classList.toggle('hidden', show);
  document.getElementById('login-title').textContent = show ? 'Xác thực 2 lớp' : 'Chào mừng trở lại';
  document.getElementById('login-subtitle').textContent = show
    ? 'Tài khoản của bạn đã bật xác thực 2 lớp'
    : 'Đăng nhập để tiếp tục học tập';
  hideError();
  if (show) {
    setRecoveryMode(false);
    document.getElementById('twofa-code').focus();
  }
}

function setRecoveryMode(on) {
  recoveryMode = on;
  const input = document.getElementById('twofa-code');
  input.value = '';
  input.maxLength = on ? 9 : 6;
  input.inputMode = on ? 'text' : 'numeric';
  input.autocomplete = on ? 'off' : 'one-time-code';
  input.placeholder = on ? 'xxxx-xxxx' : '123456';
  document.getElementById('twofa-label').textContent = on ? 'Mã dự phòng' : 'Mã xác thực';
  document.getElementById('twofa-hint').textContent = on
    ? 'Nhập một trong các mã dự phòng bạn đã lưu khi bật xác thực 2 lớp. Mỗi mã chỉ dùng được một lần.'
    : 'Mở ứng dụng Authenticator trên điện thoại và nhập mã 6 số của EngPro.';
  document.getElementById('twofa-switch').textContent = on ? 'Dùng mã 6 số' : 'Dùng mã dự phòng';
}

function toggleRecoveryMode() {
  setRecoveryMode(!recoveryMode);
  hideError();
  document.getElementById('twofa-code').focus();
}

function backToPassword() {
  showTwofaStep(false);
  document.getElementById('password').value = '';
  document.getElementById('password').focus();
}

async function handleTwofa(e) {
  e.preventDefault();
  const input = document.getElementById('twofa-code');
  const code  = input.value.trim();
  if (!recoveryMode && !/^\d{6}$/.test(code)) return showError('Mã xác thực gồm 6 chữ số');

  const btn = document.getElementById('twofa-btn');
  btn.innerHTML = '<span class="material-symbols-outlined text-base animate-spin">sync</span> Đang kiểm tra...';
  btn.disabled = true;
  hideError();
  try {
    const res  = await fetch('/api/auth/login/2fa', {
      method:      'POST',
      headers:     { 'Content-Type': 'application/json' },
      credentials: 'include',
      body:        JSON.stringify({ code }),
    });
    const json = await res.json();
    if (json.success) return finishLogin(json.data);

    if (res.status === 429 || /hết hạn|đăng nhập lại/.test(json.message || '')) {
      backToPassword();
    } else {
      input.value = '';
      input.focus();
    }
    showError(json.message || 'Mã xác thực không đúng');
  } catch {
    showError('Không thể kết nối đến server.');
  }
  btn.innerHTML = 'Xác nhận';
  btn.disabled = false;
}

// Điền sẵn email (sau khi đặt lại mật khẩu) và mang email sang trang quên mật khẩu
(() => {
  const email = new URLSearchParams(location.search).get('email');
  if (email) document.getElementById('email').value = email;
  document.getElementById('forgot-link').addEventListener('click', e => {
    const typed = document.getElementById('email').value.trim();
    if (typed) e.currentTarget.href = 'forgot-password.html?email=' + encodeURIComponent(typed);
  });
})();

function showError(msg) {
  document.getElementById('error-msg').textContent = msg;
  document.getElementById('error-alert').classList.remove('hidden');
  const twofa = !document.getElementById('twofa-form').classList.contains('hidden');
  (twofa ? ['twofa-code'] : ['email', 'password'])
    .forEach(id => document.getElementById(id).classList.add('border-error'));
}

function hideError() {
  document.getElementById('error-alert').classList.add('hidden');
  ['email', 'password', 'twofa-code'].forEach(id => document.getElementById(id).classList.remove('border-error'));
}

function resetBtn() {
  const btn = document.getElementById('submit-btn');
  btn.innerHTML = '<span class="material-symbols-outlined text-base">login</span> Đăng nhập';
  btn.disabled = false;
}

function togglePassword() {
  const inp  = document.getElementById('password');
  const icon = document.getElementById('eye-icon');
  if (inp.type === 'password') {
    inp.type = 'text';
    icon.textContent = 'visibility_off';
  } else {
    inp.type = 'password';
    icon.textContent = 'visibility';
  }
}
