// Dùng chung cho bảng điều khiển giảng viên và quản trị. Mỗi bảng có main.js định nghĩa onSection(id) để tải dữ liệu của mục vừa mở.
function esc(value) {
  return String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// Menu bên trên điện thoại: trượt ra khi bấm nút menu, đóng khi chọn mục hoặc bấm ra ngoài
function toggleSidebar(open) {
  document.getElementById('sidebar').classList.toggle('-translate-x-full', !open);
  document.getElementById('sidebar-overlay').classList.toggle('hidden', !open);
}

function showSection(id) {
  const section = document.getElementById('section-' + id);
  document.querySelectorAll('.section').forEach(s => s.classList.toggle('active', s === section));
  const navId = 'nav-' + (section.dataset.nav || id);   // trang soạn khóa học thuộc mục Khóa học của tôi
  document.querySelectorAll('[id^="nav-"]').forEach(el => {
    if (el.id === navId) el.setAttribute('aria-current', 'page');
    else el.removeAttribute('aria-current');
  });
  document.getElementById('page-title').textContent = section.dataset.title;
  document.querySelector('main').scrollTo({ top: 0 });
  toggleSidebar(false);
  onSection(id);
}

function closeModal(id) { document.getElementById(id).classList.add('hidden'); }

async function doLogout() {
  await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  sessionStorage.removeItem('engpro_user');
  window.location.href = 'login.html';
}
