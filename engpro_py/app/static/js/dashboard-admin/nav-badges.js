// Số việc đang chờ xử lý hiện ngay trên menu bên trái: khóa chờ duyệt, đăng ký chờ duyệt, tin nhắn liên hệ mới
const NAV_BADGES = ['approve-badge', 'enrollments-badge', 'contact-badge'];
function setNavBadge(id, count) {
  const badge = document.getElementById(id);
  badge.textContent = count > 99 ? '99+' : count;
  badge.classList.toggle('hidden', !count);
  const anyPending = NAV_BADGES.some(b => !document.getElementById(b).classList.contains('hidden'));
  document.getElementById('menu-dot').classList.toggle('hidden', !anyPending);
}
function setContactBadge(unread) { setNavBadge('contact-badge', unread); }

async function refreshNavBadges() {
  try {
    const json = await fetch('/api/admin/pending-counts', { credentials: 'include' }).then(r => r.json());
    if (!json.success) return;
    setNavBadge('approve-badge', json.data.courses);
    setNavBadge('enrollments-badge', json.data.enrollments);
    setNavBadge('contact-badge', json.data.contact);
  } catch {}
}

// Hiện số ngay khi mở trang, rồi cứ mỗi phút cập nhật lại: học viên đăng ký hay giảng viên gửi duyệt
// trong lúc admin đang mở trang thì con số tự tăng mà không cần tải lại
refreshNavBadges();
setInterval(() => { if (document.visibilityState === 'visible') refreshNavBadges(); }, 60 * 1000);
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') refreshNavBadges(); });
