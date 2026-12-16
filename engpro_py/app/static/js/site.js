// Người đang đăng nhập, máy chủ gửi kèm trang: nút Đăng ký học dùng được ngay, không chờ /api/auth/me trả lời
window.__engproUser = JSON.parse(document.getElementById('current-user')?.textContent || 'null');

// Dùng chung cho các trang có thanh điều hướng: mở/đóng menu trên màn hình nhỏ
(() => {
  const btn = document.getElementById('mobile-menu-btn');
  const menu = document.getElementById('mobile-menu');
  btn.addEventListener('click', () => {
    const open = !menu.classList.toggle('hidden');
    btn.firstElementChild.textContent = open ? 'close' : 'menu';
    btn.setAttribute('aria-expanded', String(open));
  });
})();
