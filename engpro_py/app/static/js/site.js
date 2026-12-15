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

// Nạp lại một phần trang: lấy HTML mới từ máy chủ rồi thay đúng các khối có id trong danh sách.
// Dùng sau khi người dùng thao tác (đăng ký, đánh giá...) để phần hiển thị chỉ có một nơi dựng là template.
async function refreshParts(ids, url = location.href) {
  const res = await fetch(url, { credentials: 'include' });
  if (res.redirected) { location.href = res.url; return; }   // phiên hết hạn: máy chủ chuyển sang trang đăng nhập
  if (!res.ok) throw new Error('Không thể kết nối server');
  const page = new DOMParser().parseFromString(await res.text(), 'text/html');
  for (const id of ids) {
    const next = page.getElementById(id);
    if (next) document.getElementById(id)?.replaceWith(document.adoptNode(next));
  }
}
