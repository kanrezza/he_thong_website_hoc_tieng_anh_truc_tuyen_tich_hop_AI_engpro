// Lọc khóa học theo chứng chỉ
let activeFilter = document.querySelector('.filter-tab.bg-primary')?.dataset.filter || 'all';

function filterCourses(type) {
  activeFilter = type;
  document.querySelectorAll('.filter-tab').forEach(tab => {
    const on = tab.dataset.filter === type;
    ['bg-primary', 'text-white'].forEach(c => tab.classList.toggle(c, on));
    ['bg-surface-low', 'text-on-surface-variant', 'border', 'border-outline-variant'].forEach(c => tab.classList.toggle(c, !on));
  });
  document.querySelectorAll('.course-card').forEach(card => {
    card.classList.toggle('hidden', type !== 'all' && card.dataset.type !== type);
  });
}
document.getElementById('filter-tabs').addEventListener('click', e => {
  const tab = e.target.closest('[data-filter]');
  if (tab) filterCourses(tab.dataset.filter);
});

// Hộp thoại đăng ký và thanh toán nằm trong js/enroll.js (dùng chung với trang chi tiết khóa học)
document.addEventListener('click', e => {
  const btn = e.target.closest('[data-enroll]');
  if (!btn) return;
  EngProEnroll.open(JSON.parse(btn.dataset.enroll), {
    onDone: async () => {
      const banner = document.getElementById('enroll-success-banner');
      banner.classList.remove('hidden');
      banner.scrollIntoView({ behavior: 'smooth', block: 'center' });
      setTimeout(() => banner.classList.add('hidden'), 4000);
      await refreshParts(['course-grid']);
      filterCourses(activeFilter);
    },
  });
});

// ?course=ID (ví dụ từ gợi ý của test xếp loại): cuộn tới khóa đó và làm nổi bật
const focusCard = document.getElementById('course-' + new URLSearchParams(location.search).get('course'));
if (focusCard) {
  focusCard.classList.add('ring-4', 'ring-accent/60');
  focusCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
}
