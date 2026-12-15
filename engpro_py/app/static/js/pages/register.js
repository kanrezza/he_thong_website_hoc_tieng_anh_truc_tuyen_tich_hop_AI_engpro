// Password strength
document.getElementById('reg-password').addEventListener('input', function() {
  const val = this.value;
  const bars = ['bar1','bar2','bar3','bar4'];
  const label = document.getElementById('strength-label');
  const colors = ['bg-error','bg-orange-400','bg-yellow-400','bg-green-500'];
  const labels = ['','Yếu','Trung bình','Khá','Mạnh'];
  let strength = 0;
  if (val.length >= 6) strength++;
  if (val.length >= 10) strength++;
  if (/[A-Z]/.test(val) || /[0-9]/.test(val)) strength++;
  if (/[!@#$%^&*]/.test(val)) strength++;

  bars.forEach((id, i) => {
    const el = document.getElementById(id);
    el.className = 'h-1 flex-1 rounded-full ' + (i < strength ? colors[strength - 1] : 'bg-outline-variant/40');
  });
  label.textContent = val ? `Độ mạnh: ${labels[strength] || labels[1]}` : '';
});

function togglePwd(inputId, iconId) {
  const inp = document.getElementById(inputId);
  const icon = document.getElementById(iconId);
  inp.type = inp.type === 'password' ? 'text' : 'password';
  icon.textContent = inp.type === 'password' ? 'visibility' : 'visibility_off';
}

// Role card highlight + hiện/ẩn CV upload
document.querySelectorAll('.role-card input').forEach(radio => {
  radio.addEventListener('change', function() {
    document.querySelectorAll('.role-card').forEach(card => {
      const lbl = card.querySelector('.role-label');
      const chk = card.querySelector('.role-check');
      lbl.classList.remove('border-secondary','bg-blue-50');
      lbl.classList.add('border-outline-variant');
      chk.classList.add('hidden');
      chk.classList.remove('flex');
    });
    const lbl = this.closest('.role-card').querySelector('.role-label');
    const chk = this.closest('.role-card').querySelector('.role-check');
    lbl.classList.add('border-secondary','bg-blue-50');
    lbl.classList.remove('border-outline-variant');
    chk.classList.remove('hidden');
    chk.classList.add('flex');

    // Hiện CV upload khi chọn Giảng viên
    const cvSection = document.getElementById('cv-upload-section');
    if (this.value === 'gv') {
      cvSection.classList.remove('hidden');
    } else {
      cvSection.classList.add('hidden');
      clearCV();
    }
  });
});

// CV file handling
function onCVChange(input) {
  const file = input.files[0];
  if (!file) return;
  const maxSize = 10 * 1024 * 1024;
  if (file.size > maxSize) {
    document.getElementById('cv-error').textContent = 'File quá lớn, tối đa 10 MB.';
    document.getElementById('cv-error').classList.remove('hidden');
    input.value = '';
    return;
  }
  document.getElementById('cv-error').classList.add('hidden');
  document.getElementById('cv-filename').textContent = file.name;
  document.getElementById('cv-preview').classList.remove('hidden');
  document.getElementById('cv-drop-zone').classList.add('border-secondary', 'bg-white');
}

function clearCV() {
  document.getElementById('cv-file').value = '';
  document.getElementById('cv-preview').classList.add('hidden');
  document.getElementById('cv-error').classList.add('hidden');
  document.getElementById('cv-drop-zone').classList.remove('border-secondary', 'bg-white');
}

// Drag & drop
const dropZone = document.getElementById('cv-drop-zone');
if (dropZone) {
  dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('border-secondary','bg-white'); });
  dropZone.addEventListener('dragleave', () => { if (!document.getElementById('cv-file').files[0]) dropZone.classList.remove('border-secondary','bg-white'); });
  dropZone.addEventListener('drop', e => {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (file) {
      document.getElementById('cv-file').files = e.dataTransfer.files;
      onCVChange(document.getElementById('cv-file'));
    }
  });
}

function goStep1() {
  document.getElementById('step-2').classList.add('hidden');
  document.getElementById('step-1').classList.remove('hidden');
  setStep(1);
}

function goStep2() {
  const name = document.getElementById('reg-name').value.trim();
  const email = document.getElementById('reg-email').value.trim();
  const pwd = document.getElementById('reg-password').value;
  const confirm = document.getElementById('reg-confirm').value;
  const errEl = document.getElementById('step1-error');
  const errMsg = document.getElementById('step1-error-msg');

  if (!name) { showStep1Error('Vui lòng nhập họ tên.'); return; }
  if (!email || !/\S+@\S+\.\S+/.test(email)) { showStep1Error('Email không hợp lệ.'); return; }
  if (pwd.length < 8) { showStep1Error('Mật khẩu phải có ít nhất 8 ký tự.'); return; }
  if (new TextEncoder().encode(pwd).length > 72) { showStep1Error('Mật khẩu tối đa 72 ký tự.'); return; }
  if (pwd !== confirm) { showStep1Error('Mật khẩu xác nhận không khớp.'); return; }

  errEl.classList.add('hidden');
  document.getElementById('step-1').classList.add('hidden');
  document.getElementById('step-2').classList.remove('hidden');
  setStep(2);
}

async function goStep3() {
  const name     = document.getElementById('reg-name').value.trim();
  const email    = document.getElementById('reg-email').value.trim().toLowerCase();
  const password = document.getElementById('reg-password').value;
  const roleEl   = document.querySelector('input[name="role"]:checked');
  const role     = roleEl ? roleEl.value : 'user';
  const roleNames = { user: 'Người học', gv: 'Giảng viên' };

  // Validate CV nếu là GV
  if (role === 'gv') {
    const cvFile = document.getElementById('cv-file').files[0];
    if (!cvFile) {
      showStep2Error('Vui lòng nộp CV để đăng ký tài khoản giảng viên.');
      return;
    }
  }

  // Loading state
  const btn = document.querySelector('#step-2 .flex.gap-3 button:last-child');
  const origText = btn.textContent;
  btn.disabled = true;
  btn.innerHTML = '<span style="display:inline-block;animation:spin 1s linear infinite">⟳</span> Đang tạo...';

  try {
    // Dùng FormData để gửi kèm file CV
    const formData = new FormData();
    formData.append('name',     name);
    formData.append('email',    email);
    formData.append('password', password);
    formData.append('role',     role);
    const cvFile = document.getElementById('cv-file').files[0];
    if (cvFile) formData.append('cv', cvFile);

    const res  = await fetch('/api/auth/register', {
      method: 'POST',
      body:   formData,   // KHÔNG set Content-Type — browser tự set multipart/form-data
    });
    const json = await res.json();

    if (!json.success) {
      showStep2Error(json.message || 'Đăng ký thất bại. Vui lòng thử lại.');
      btn.disabled = false; btn.textContent = origText;
      return;
    }

    // Hiển thị màn hình thành công
    document.getElementById('done-name').textContent  = name;
    document.getElementById('done-email').textContent = email;
    document.getElementById('done-role').textContent  = roleNames[role] || 'Người học';

    // Nếu là GV: thêm ghi chú chờ duyệt
    if (role === 'gv') {
      const note = document.createElement('p');
      note.className = 'text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-xl px-3 py-2 mt-2';
      note.textContent = 'Tài khoản giảng viên đang chờ Admin phê duyệt. Bạn sẽ nhận thông báo khi được kích hoạt.';
      document.getElementById('done-role').closest('.bg-surface-low').after(note);
    }

    document.getElementById('step-2').classList.add('hidden');
    document.getElementById('step-3').classList.remove('hidden');
    setStep(3);

  } catch (err) {
    showStep2Error('Không thể kết nối đến máy chủ. Vui lòng kiểm tra mạng rồi thử lại.');
    btn.disabled = false; btn.textContent = origText;
  }
}

function showStep2Error(msg) {
  // Tái dùng step1-error cho step2 hoặc alert đơn giản
  let errEl = document.getElementById('step2-error');
  if (!errEl) {
    errEl = document.createElement('div');
    errEl.id = 'step2-error';
    errEl.className = 'mb-4 bg-red-50 border border-red-200 rounded-xl px-4 py-3 flex items-center gap-2';
    errEl.innerHTML = '<span class="material-symbols-outlined text-error text-sm">error</span><p class="text-xs text-error font-medium"></p>';
    document.getElementById('step-2').prepend(errEl);
  }
  errEl.querySelector('p').textContent = msg;
  errEl.classList.remove('hidden');
}

function showStep1Error(msg) {
  document.getElementById('step1-error-msg').textContent = msg;
  document.getElementById('step1-error').classList.remove('hidden');
}

function setStep(n) {
  [1,2,3].forEach(i => {
    const dot = document.getElementById(`step${i}-dot`);
    if (i < n) {
      dot.className = 'w-7 h-7 rounded-full bg-green-500 text-white flex items-center justify-center text-xs font-bold';
      dot.innerHTML = '<span class="material-symbols-outlined text-sm">check</span>';
    } else if (i === n) {
      dot.className = 'w-7 h-7 rounded-full bg-primary text-white flex items-center justify-center text-xs font-bold';
      dot.textContent = i;
    } else {
      dot.className = 'w-7 h-7 rounded-full bg-outline-variant text-white flex items-center justify-center text-xs font-bold';
      dot.textContent = i;
    }
  });
}
